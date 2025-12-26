from flask import Flask
from flask_migrate import Migrate
from main.config import Config
from main.models import db
from milestone.controller.milestone_controller import milestone_bp
from debug.debug import DebugController

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)
migrate = Migrate(app, db)

# Register the milestone blueprint
app.register_blueprint(milestone_bp)

# Initialize Debug Controller
debug_controller = DebugController(app, db)

if __name__ == '__main__':
    app.run(debug=True)