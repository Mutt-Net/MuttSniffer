from flask import Blueprint, jsonify
from backend.picks import compute_picks

picks_bp = Blueprint('picks', __name__)


@picks_bp.get('/picks')
def picks():
    return jsonify(compute_picks())
