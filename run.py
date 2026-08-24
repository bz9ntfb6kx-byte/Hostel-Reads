from nivaas import create_app
from scripts.seed import populate

app = create_app()

with app.app_context():
    populate(app)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=48721, debug=True)
