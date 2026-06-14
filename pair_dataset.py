import os
import shutil

photos_dir = "CUFSF Dataset/photos"
sketches_dir = "CUFSF Dataset/sketches"
output_dir = "dataset"

os.makedirs(output_dir, exist_ok=True)

photos = os.listdir(photos_dir)
sketches = os.listdir(sketches_dir)

# Create a mapping: cleaned sketch name → actual sketch file
sketch_map = {}

for s in sketches:
    base_name = s.replace("-sz1", "")
    sketch_map[base_name] = s

# Pairing
for p in photos:
    if p in sketch_map:
        sketch_file = sketch_map[p]

        person_name = p.split('.')[0]
        person_folder = os.path.join(output_dir, person_name)
        os.makedirs(person_folder, exist_ok=True)

        shutil.copy(os.path.join(photos_dir, p),
                    os.path.join(person_folder, "photo.jpg"))

        shutil.copy(os.path.join(sketches_dir, sketch_file),
                    os.path.join(person_folder, "sketch.jpg"))

print("✅ Dataset paired perfectly")