from __future__ import annotations

from typing import Any

from bson import ObjectId
from flask import Blueprint, abort, redirect, render_template, request, url_for

from auth import get_current_user_optional, require_admin
from db import get_db
from forms import CommentForm, DonateForm, EditCampaignForm, NewCampaignForm
from models import doc_with_id, utc_now

campaign_bp = Blueprint("campaign", __name__)


def _campaign_doc(doc: dict) -> dict:
    d = doc_with_id(doc)
    d["created_by_id"] = str(doc.get("created_by_id", ""))
    return d


def get_campaign_detail_context(
    campaign_id: str,
    *,
    donate_form: DonateForm | None = None,
    comment_form: CommentForm | None = None,
) -> dict[str, Any]:
    """Build template context for campaign_detail; aborts 404 if not found or hidden."""
    current_user = get_current_user_optional()
    db = get_db()
    try:
        oid = ObjectId(campaign_id)
    except Exception:
        abort(404)

    campaign = db.charity_campaigns.find_one({"_id": oid})
    if campaign is None or (
        campaign.get("status") != "open"
        and (not current_user or current_user.get("role") != "admin")
    ):
        abort(404)

    agg = db.donations.aggregate(
        [
            {"$match": {"campaign_id": oid}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}},
        ]
    )
    row = next(agg, None)
    total = row["total"] if row else 0

    comments = list(db.comments.find({"campaign_id": oid}).sort("created_at", -1))
    user_ids = {c["user_id"] for c in comments}
    users_map = {str(u["_id"]): u for u in db.users.find({"_id": {"$in": list(user_ids)}})}

    likes_collection = db["comment_likes"]
    likes_count: dict[str, int] = {}
    user_likes: set[str] = set()

    for c in comments:
        c["id"] = str(c["_id"])
        c["user_id"] = str(c["user_id"])
        u = users_map.get(c["user_id"])
        c["user"] = {"email": u["email"]} if u else {"email": "?"}

        count = likes_collection.count_documents({"comment_id": c["_id"]})
        likes_count[c["id"]] = count
        if current_user and likes_collection.find_one(
            {"comment_id": c["_id"], "user_id": ObjectId(current_user["id"])}
        ):
            user_likes.add(c["id"])

    campaign_doc = _campaign_doc(campaign)
    campaign_doc["comments"] = comments

    if donate_form is None and current_user and campaign.get("status") == "open":
        donate_form = DonateForm()
    if comment_form is None and current_user:
        comment_form = CommentForm()

    return {
        "user": current_user,
        "campaign": campaign_doc,
        "total": total,
        "likes_count": likes_count,
        "user_likes": user_likes,
        "donate_form": donate_form,
        "comment_form": comment_form,
    }


@campaign_bp.route("/")
def index():
    current_user = get_current_user_optional()
    db = get_db()
    campaigns = list(
        db.charity_campaigns.find({"status": "open"}).sort("created_at", -1)
    )
    totals_map: dict[str, int] = {}
    for c in campaigns:
        cid = c["_id"]
        agg = db.donations.aggregate(
            [
                {"$match": {"campaign_id": cid}},
                {"$group": {"_id": None, "total": {"$sum": "$amount"}}},
            ]
        )
        r = next(agg, None)
        totals_map[str(cid)] = r["total"] if r else 0

    return render_template(
        "campaigns_list.html",
        user=current_user,
        campaigns=[_campaign_doc(c) for c in campaigns],
        totals=totals_map,
    )


@campaign_bp.route("/campaigns/<campaign_id>")
def campaign_detail(campaign_id: str):
    ctx = get_campaign_detail_context(campaign_id)
    return render_template("campaign_detail.html", **ctx)


@campaign_bp.route("/admin/campaigns", methods=["GET", "POST"])
def admin_campaigns():
    if request.method == "POST":
        return _create_campaign()
    current_user = require_admin()
    campaigns = list(get_db().charity_campaigns.find({}).sort("created_at", -1))
    return render_template(
        "admin_campaigns.html",
        user=current_user,
        campaigns=[_campaign_doc(c) for c in campaigns],
    )


def _create_campaign():
    current_user = require_admin()
    form = NewCampaignForm()
    if form.validate_on_submit():
        title = (form.title.data or "").strip()
        description = (form.description.data or "").strip()
        if not title:
            return render_template("new_campaign.html", form=form), 400
        if not description:
            return render_template("new_campaign.html", form=form), 400

        target_status = form.target_status.data
        if target_status not in ("open", "closed"):
            target_status = "open"
        get_db().charity_campaigns.insert_one(
            {
                "title": title,
                "description": description,
                "created_by_id": ObjectId(current_user["id"]),
                "created_at": utc_now(),
                "status": target_status,
            }
        )
        return redirect(url_for("campaign.admin_campaigns"), code=303)
    return render_template("new_campaign.html", form=form), 400


@campaign_bp.route("/admin/campaigns/new", methods=["GET"])
def new_campaign():
    require_admin()
    return render_template("new_campaign.html", form=NewCampaignForm())


@campaign_bp.route(
    "/admin/campaigns/<campaign_id>/edit", methods=["GET", "POST"]
)
def edit_campaign(campaign_id: str):
    current_user = require_admin()
    try:
        oid = ObjectId(campaign_id)
    except Exception:
        abort(404)
    doc = get_db().charity_campaigns.find_one({"_id": oid})
    if doc is None:
        abort(404)

    if request.method == "GET":
        form = EditCampaignForm(
            data={
                "title": doc["title"],
                "description": doc["description"],
                "status_value": doc.get("status", "open"),
            }
        )
    else:
        form = EditCampaignForm()

    if form.validate_on_submit():
        title = (form.title.data or "").strip()
        description = (form.description.data or "").strip()
        if not title or not description:
            return (
                render_template(
                    "edit_campaign.html",
                    user=current_user,
                    form=form,
                    campaign=_campaign_doc(doc),
                ),
                400,
            )
        status_value = form.status_value.data
        if status_value not in ("open", "closed"):
            status_value = "open"
        result = get_db().charity_campaigns.update_one(
            {"_id": oid},
            {"$set": {"title": title, "description": description, "status": status_value}},
        )
        if result.matched_count == 0:
            abort(404)
        return redirect(url_for("campaign.admin_campaigns"), code=303)

    if request.method == "POST":
        return (
            render_template(
                "edit_campaign.html",
                user=current_user,
                form=form,
                campaign=_campaign_doc(doc),
            ),
            400,
        )
    return render_template(
        "edit_campaign.html",
        user=current_user,
        form=form,
        campaign=_campaign_doc(doc),
    )
