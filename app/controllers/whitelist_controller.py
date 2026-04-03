from flask import Blueprint, request, jsonify
from app.models.user import User
from app.repositories.user_repository import UserRepository

whitelist_bp = Blueprint("whitelist_bp", __name__)

user_repo = UserRepository()

# test user（先写死，方便测试）
user_repo.create(User("u1", "yifan", "yifan@test.com", []))


@whitelist_bp.route("/whitelist/<user_id>", methods=["GET"])
def get_whitelist(user_id):
    user = user_repo.get_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify({"trusted_merchants": user.trusted_merchants})


@whitelist_bp.route("/whitelist/<user_id>", methods=["POST"])
def add_whitelist(user_id):
    user = user_repo.get_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json()
    merchant = data.get("merchant")

    if merchant and merchant not in user.trusted_merchants:
        user.trusted_merchants.append(merchant)

    return jsonify({"trusted_merchants": user.trusted_merchants})


@whitelist_bp.route("/whitelist/<user_id>", methods=["DELETE"])
def remove_whitelist(user_id):
    user = user_repo.get_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json()
    merchant = data.get("merchant")

    if merchant in user.trusted_merchants:
        user.trusted_merchants.remove(merchant)

    return jsonify({"trusted_merchants": user.trusted_merchants})
