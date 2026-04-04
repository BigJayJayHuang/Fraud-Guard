from flask import Blueprint, request, jsonify
from app.models.user import User
from app.repositories.user_repository import UserRepository

whitelist_bp = Blueprint("whitelist_bp", __name__)

user_repo = UserRepository()

existing_user = user_repo.get_by_id("u1")
if not existing_user:
    user_repo.create(User("u1", "siyuan", "siyuan@test.com", []))


@whitelist_bp.route("/whitelist/<user_id>", methods=["GET"])
def get_whitelist(user_id):
    user = user_repo.get_by_id(user_id)
    if not user:
        return jsonify({"status": "error", "error": "User not found"}), 404

    return jsonify({
        "status": "success",
        "trusted_merchants": user.trusted_merchants
    }), 200


@whitelist_bp.route("/whitelist/<user_id>", methods=["POST"])
def add_whitelist(user_id):
    user = user_repo.get_by_id(user_id)
    if not user:
        return jsonify({"status": "error", "error": "User not found"}), 404

    data = request.get_json(silent=True) or {}
    merchant = (data.get("merchant") or data.get("merchant_name") or "").strip()

    if not merchant:
        return jsonify({"status": "error", "error": "Merchant is required"}), 400

    existing_lower = [m.lower() for m in user.trusted_merchants]
    if merchant.lower() not in existing_lower:
        user.trusted_merchants.append(merchant)

    return jsonify({
        "status": "success",
        "message": "Merchant added to whitelist.",
        "trusted_merchants": user.trusted_merchants
    }), 200


@whitelist_bp.route("/whitelist/<user_id>", methods=["DELETE"])
def remove_whitelist(user_id):
    user = user_repo.get_by_id(user_id)
    if not user:
        return jsonify({"status": "error", "error": "User not found"}), 404

    data = request.get_json(silent=True) or {}
    merchant = (data.get("merchant") or data.get("merchant_name") or "").strip()

    if not merchant:
        return jsonify({"status": "error", "error": "Merchant is required"}), 400

    matched = None
    for item in user.trusted_merchants:
        if item.lower() == merchant.lower():
            matched = item
            break

    if matched:
        user.trusted_merchants.remove(matched)

    return jsonify({
        "status": "success",
        "message": "Merchant removed from whitelist.",
        "trusted_merchants": user.trusted_merchants
    }), 200