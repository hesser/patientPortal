from app import app, db

def migrate():
     with app.app_context():
         # This will create the new columns
         db.create_all()
         print("Database schema updated successfully.")

if __name__ == '__main__':
      migrate()
