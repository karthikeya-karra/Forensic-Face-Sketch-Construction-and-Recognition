import os
import shutil
from app import app
from models import db, Person

DATASET_FOLDER = "criminal_dataset"
DEST_FOLDER = "static/person_db"

def fix_dataset():

    with app.app_context():

        if not os.path.exists(DEST_FOLDER):
            os.makedirs(DEST_FOLDER)

        count = 0

        for person_name in os.listdir(DATASET_FOLDER):

            person_folder = os.path.join(DATASET_FOLDER, person_name)

            if not os.path.isdir(person_folder):
                continue

            for image_file in os.listdir(person_folder):

                source = os.path.join(person_folder, image_file)

                if not os.path.isfile(source):
                    continue

                filename = f"{person_name}_{image_file}"

                destination = os.path.join(DEST_FOLDER, filename)

                shutil.copy(source, destination)

                # Update database records that match the person
                persons = Person.query.filter(
                    Person.name.like(person_name.replace("_", " "))
                ).all()

                for p in persons:
                    p.image_path = filename

                count += 1

        db.session.commit()

        print("Images fixed:", count)

if __name__ == "__main__":
    fix_dataset()