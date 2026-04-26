from datetime import datetime

from bson import ObjectId
from flask import Blueprint, abort, jsonify, redirect, render_template, request, url_for

from auth import get_current_user
from db import get_db
from forms import CommentForm, EditCommentForm
from models import doc_with_id, utc_now
from routes.campaign import get_campaign_detail_context

comment_bp = Blueprint("comment", __name__)


@comment_bp.route("/campaigns/<campaign_id>/comments", methods=["POST"])
def create_comment(campaign_id: str):
    current_user = get_current_user()
    form = CommentForm()
    if form.validate_on_submit():
        try:
            oid = ObjectId(campaign_id)
        except Exception:
            abort(404, description="Campaign not found")
        db = get_db()
        campaign = db.charity_campaigns.find_one({"_id": oid})
        if campaign is None:
            abort(404, description="Campaign not found")
        content = (form.content.data or "").strip()
        if not content:
            ctx = get_campaign_detail_context(
                campaign_id, comment_form=form
            )
            return (
                render_template("campaign_detail.html", **ctx),
                400,
            )
        db.comments.insert_one(
            {
                "content": content,
                "user_id": ObjectId(current_user["id"]),
                "campaign_id": oid,
                "created_at": utc_now(),
            }
        )
        return redirect(
            url_for("campaign.campaign_detail", campaign_id=campaign_id),
            code=303,
        )
    ctx = get_campaign_detail_context(campaign_id, comment_form=form)
    return render_template("campaign_detail.html", **ctx), 400


@comment_bp.route("/comments/<comment_id>/delete", methods=["POST"])
def delete_comment(comment_id: str):
    current_user = get_current_user()
    try:
        oid = ObjectId(comment_id)
    except Exception:
        abort(404, description="Comment not found")
    comment = get_db().comments.find_one({"_id": oid})
    if comment is None:
        abort(404, description="Comment not found")
    if str(comment["user_id"]) != current_user["id"] and current_user.get("role") != "admin":
        abort(403, description="You don't have permission to delete this comment")
    campaign_id = str(comment["campaign_id"])
    get_db().comments.delete_one({"_id": oid})
    return redirect(
        url_for("campaign.campaign_detail", campaign_id=campaign_id),
        code=303,
    )


@comment_bp.route("/comments/<comment_id>/edit", methods=["GET", "POST"])
def edit_comment(comment_id: str):
    current_user = get_current_user()
    try:
        oid = ObjectId(comment_id)
    except Exception:
        abort(404, description="Comment not found")
    comment = get_db().comments.find_one({"_id": oid})
    if comment is None:
        abort(404, description="Comment not found")
    if str(comment["user_id"]) != current_user["id"] and current_user.get("role") != "admin":
        abort(403, description="You don't have permission to edit this comment")

    if request.method == "GET":
        form = EditCommentForm(
            data={"content": comment.get("content", "")}
        )
    else:
        form = EditCommentForm()
    c = doc_with_id(comment)
    c["campaign_id"] = str(comment["campaign_id"])
    if form.validate_on_submit():
        content = (form.content.data or "").strip()
        if not content:
            return (
                render_template(
                    "edit_comment.html",
                    user=current_user,
                    form=form,
                    comment=c,
                ),
                400,
            )
        get_db().comments.update_one({"_id": oid}, {"$set": {"content": content}})
        return redirect(
            url_for("campaign.campaign_detail", campaign_id=c["campaign_id"]),
            code=303,
        )
    if request.method == "POST":
        return (
            render_template("edit_comment.html", user=current_user, form=form, comment=c),
            400,
        )
    return render_template("edit_comment.html", user=current_user, form=form, comment=c)


@comment_bp.route("/comments/<comment_id>/like", methods=["POST"])
def like_comment(comment_id: str):
    current_user = get_current_user()
    try:
        oid = ObjectId(comment_id)
    except Exception:
        abort(404, description="Comment not found")
    comment = get_db().comments.find_one({"_id": oid})
    if not comment:
        abort(404, description="Comment not found")
    likes_collection = get_db()["comment_likes"]
    existing = likes_collection.find_one(
        {"comment_id": oid, "user_id": ObjectId(current_user["id"])}
    )
    if existing:
        likes_collection.delete_one({"_id": existing["_id"]})
    else:
        likes_collection.insert_one(
            {
                "comment_id": oid,
                "user_id": ObjectId(current_user["id"]),
                "created_at": datetime.utcnow(),
            }
        )
    count = likes_collection.count_documents({"comment_id": oid})
    liked = (
        likes_collection.find_one(
            {"comment_id": oid, "user_id": ObjectId(current_user["id"])}
        )
        is not None
    )
    return jsonify(count=count, liked=liked)