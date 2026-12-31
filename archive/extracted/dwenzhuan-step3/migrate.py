"""បង្កើត tables ដំបូង៖ python migrate.py
ចំណាំ៖ create_all() មិនកែ table ដែលមានរួចទេ"""
from app import app
from extensions import db

with app.app_context():
    db.create_all()
    print("បង្កើត tables រួចរាល់:", ", ".join(db.metadata.tables))
