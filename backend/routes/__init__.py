def register_routes(app):
    from backend.routes.cars import cars_bp
    from backend.routes.parts import parts_bp
    from backend.routes.summary import summary_bp
    from backend.routes.dashboard import dashboard_bp
    from backend.routes.picks import picks_bp
    from backend.routes.internal import internal_bp
    for bp in [cars_bp, parts_bp, summary_bp, dashboard_bp, picks_bp, internal_bp]:
        app.register_blueprint(bp, url_prefix='/api')
