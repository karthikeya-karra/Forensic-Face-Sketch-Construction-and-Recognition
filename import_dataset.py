def import_dataset():
    dataset_dir = app.config['DATASET_FOLDER']

    if not os.path.exists(dataset_dir):
        print("❌ Dataset folder not found")
        return

    print(f"📂 DATASET DIR: {dataset_dir}")

    for person_name in os.listdir(dataset_dir):

        person_folder = os.path.join(dataset_dir, person_name)

        if not os.path.isdir(person_folder):
            continue

        readable_name = person_name.replace("_", " ")

        print(f"\n🔍 Processing: {readable_name}")

        # 🔍 CHECK EXISTING
        existing = Person.query.filter_by(name=readable_name).first()

        encoding = None
        selected_filename = None

        # -----------------------------
        # 📄 READ details.txt (DEBUG)
        # -----------------------------
        details_path = os.path.join(person_folder, "details.txt")

        print(f"[CHECK PATH] {details_path}")

        description = None

        if os.path.exists(details_path):
            print(f"[FOUND] details.txt")

            try:
                with open(details_path, "r", encoding="utf-8") as f:
                    description = f.read().strip()

                print(f"[CONTENT] {description[:80]}")

            except Exception as e:
                print(f"[ERROR READING] {e}")
        else:
            print(f"[MISSING] details.txt")

        if not description:
            description = "Imported dataset"
            print(f"[FALLBACK USED]")

        # -----------------------------
        # 🖼 FIND FACE IMAGE
        # -----------------------------
        for image_file in os.listdir(person_folder):

            if not image_file.lower().endswith(('.jpg', '.jpeg', '.png')):
                continue

            image_path = os.path.join(person_folder, image_file)

            encoding = get_face_encoding(image_path)

            if encoding is not None:

                filename = person_name + "_" + image_file
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

                try:
                    with open(image_path, "rb") as src:
                        with open(save_path, "wb") as dst:
                            dst.write(src.read())
                except Exception as e:
                    print(f"[IMAGE ERROR] {e}")
                    continue

                selected_filename = filename
                break

        if encoding is None:
            print(f"❌ No face found → {person_name}")
            continue

        serialized = serialize_encoding(encoding)

        # -----------------------------
        # 💾 SAVE OR UPDATE
        # -----------------------------
        if existing:
            print(f"[FOUND IN DB] {readable_name}")

            if not existing.person_details or existing.person_details in ["Imported dataset", "No details available"]:
                existing.person_details = description
                print(f"[UPDATED DESCRIPTION]")
            else:
                print(f"[SKIPPED UPDATE] Already has real description")

            existing.face_encoding = serialized

            if selected_filename:
                existing.image_path = selected_filename

        else:
            person = Person(
                name=readable_name,
                person_details=description,
                image_path=selected_filename,
                face_encoding=serialized
            )

            db.session.add(person)
            print(f"✅ Added → {readable_name}")

    db.session.commit()
    print("\n🚀 Dataset import complete")