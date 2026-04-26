from bson import ObjectId
from flask import Blueprint, abort, redirect, render_template, url_for

from auth import get_current_user, get_current_user_optional
from db import get_db
from forms import DonateForm
from models import doc_with_id, utc_now
from routes.campaign import get_campaign_detail_context

donation_bp = Blueprint("donation", __name__)


@donation_bp.route("/me/donations")
def my_donations():
    current_user = get_current_user()
    db = get_db()
    donations = list(
        db.donations.find({"user_id": ObjectId(current_user["id"])}).sort("created_at", -1)
    )
    campaign_ids = [d["campaign_id"] for d in donations]
    campaigns_map = {
        str(c["_id"]): c
        for c in db.charity_campaigns.find({"_id": {"$in": campaign_ids}})
    }
    result = []
    for d in donations:
        r = doc_with_id(d)
        r["campaign"] = campaigns_map.get(str(d["campaign_id"]), {"title": "?"})
        result.append(r)

    return render_template(
        "my_donations.html",
        user=current_user,
        donations=result,
    )


@donation_bp.route("/campaigns/<campaign_id>/donate", methods=["POST"])
def donate(campaign_id: str):
    current_user = get_current_user()
    form = DonateForm()
    if form.validate_on_submit():
        try:
            oid = ObjectId(campaign_id)
        except Exception:
            abort(400, description="Invalid campaign")

        db = get_db()
        campaign = db.charity_campaigns.find_one({"_id": oid})
        if campaign is None or campaign.get("status") != "open":
            abort(400, description="This campaign is not available for donations.")

        db.donations.insert_one(
            {
                "user_id": ObjectId(current_user["id"]),
                "campaign_id": oid,
                "amount": form.amount.data,
                "created_at": utc_now(),
            }
        )
        return redirect(
            url_for("campaign.campaign_detail", campaign_id=campaign_id),
            code=303,
        )

    ctx = get_campaign_detail_context(
        campaign_id, donate_form=form, comment_form=None
    )
    return render_template("campaign_detail.html", **ctx), 400


@donation_bp.route("/top-donors")
def top_donors():
    current_user = get_current_user_optional()
    pipeline = [
        {
            "$group": {
                "_id": "$user_id",
                "donations_count": {"$sum": 1},
                "total_amount": {"$sum": "$amount"},
            }
        },
        {"$sort": {"total_amount": -1}},
        {"$limit": 10},
        {
            "$lookup": {
                "from": "users",
                "localField": "_id",
                "foreignField": "_id",
                "as": "user",
            }
        },
        {"$unwind": "$user"},
        {
            "$project": {
                "email": "$user.email",
                "donations_count": 1,
                "total_amount": 1,
            }
        },
    ]
    donors = list(get_db().donations.aggregate(pipeline))
    return render_template(
        "top_donors.html",
        user=current_user,
        donors=donors,
    )
