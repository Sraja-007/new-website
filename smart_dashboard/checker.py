import requests
import time
from .app import Website, db

def check_websites(app):
    with app.app_context():
        while True:
            websites = Website.query.all()
            for website in websites:
                try:
                    response = requests.get(website.url, timeout=5)
                    if response.status_code >= 200 and response.status_code < 300:
                        website.status = 'online'
                    else:
                        website.status = 'offline'
                except requests.exceptions.RequestException:
                    website.status = 'offline'
                db.session.commit()
            time.sleep(60) # Check every 60 seconds
