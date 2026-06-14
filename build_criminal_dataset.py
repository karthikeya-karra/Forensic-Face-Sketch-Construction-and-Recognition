import os
import shutil

DATASET_PATH = "criminal_dataset"

# 🔥 ADD / UPDATE CRIMINALS HERE
CRIMINALS = [
    {
        "name": "Vijay Mallya",
        "image": "new_data/vijay_mallya.jpg",
        "description": "Vijay Mallya, formerly of Kingfisher Airlines, is accused of defrauding Indian banks of over ₹9,000 crore."
    },
    {
        "name": "New Criminal",
        "image": "new_data/example.jpg",
        "description": "This individual is involved in organized criminal activities."
    }
]


def build_dataset():

    os.makedirs(DATASET_PATH, exist_ok=True)

    for criminal in CRIMINALS:

        name = criminal["name"]
        image_path = criminal["image"]
        description = criminal["description"]

        folder_name = name.replace(" ", "_")
        person_folder = os.path.join(DATASET_PATH, folder_name)

        os.makedirs(person_folder, exist_ok=True)

        # -----------------------------
        # 🖼 HANDLE IMAGE
        # -----------------------------
        existing_images = [
            f for f in os.listdir(person_folder)
            if f.lower().endswith(('.jpg', '.jpeg', '.png'))
        ]

        if not existing_images:
            if os.path.exists(image_path):
                filename = os.path.basename(image_path)
                dst_path = os.path.join(person_folder, filename)
                shutil.copy(image_path, dst_path)
                print(f"🖼 Image added → {name}")
            else:
                print(f"❌ Image missing → {name}")
        else:
            print(f"🖼 Image exists → {name}")

        # -----------------------------
        # 📄 HANDLE DETAILS
        # -----------------------------
        details_path = os.path.join(person_folder, "details.txt")

        # 🔥 Update mode (overwrite always)
        with open(details_path, "w", encoding="utf-8") as f:
            f.write(description)

        print(f"📄 Details updated → {name}")

    print("🚀 Dataset build/update complete (SAFE MODE)")


if __name__ == "__main__":
    build_dataset()