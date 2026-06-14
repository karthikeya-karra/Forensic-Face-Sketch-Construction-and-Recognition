import os

DATASET_PATH = r"C:\Users\Karthikeya\Downloads\Forensic Face Sketch Construction and Recognition\criminal_dataset"

# 🔥 Custom descriptions for your dataset
DESCRIPTIONS = {
    "Vijay Mallya": "Indian businessman accused of financial fraud and money laundering involving major bank loans.",
    "Veerappan": "Indian bandit and smuggler involved in sandalwood trafficking, kidnappings, and murders.",
    "Ted Bundy": "American serial killer active in the 1970s, responsible for multiple murders.",
    "Richard Ramirez": "Known as the Night Stalker, responsible for murders and assaults in California.",
    "Pablo Escobar": "Colombian drug lord and leader of the Medellín cartel.",
    "Osama bin Laden": "Founder of al-Qaeda and mastermind of the September 11 attacks.",
    "John Gotti": "American mafia boss and leader of the Gambino crime family.",
    "Jeffrey Dahmer": "American serial killer known for heinous crimes involving multiple victims.",
    "Gary Ridgway": "Known as the Green River Killer, responsible for numerous murders.",
    "Dennis Rader": "BTK Killer, responsible for a series of murders over several decades.",
    "Dawood Ibrahim": "Indian crime lord involved in organized crime and terrorism.",
    "Chhota Rajan": "Indian gangster involved in organized crime activities.",
    "Charles Sobhraj": "Serial killer known for targeting tourists across Asia.",
    "Charles Manson": "Cult leader responsible for orchestrating multiple murders.",
    "Aileen Wuornos": "American serial killer who murdered several men."
}


def add_missing_details():

    for folder in os.listdir(DATASET_PATH):

        folder_path = os.path.join(DATASET_PATH, folder)

        if not os.path.isdir(folder_path):
            continue

        details_path = os.path.join(folder_path, "details.txt")

        person_name = folder.replace("_", " ")

        if not os.path.exists(details_path):

            description = DESCRIPTIONS.get(
                person_name,
                f"{person_name} is listed in the criminal database."
            )

            with open(details_path, "w", encoding="utf-8") as f:
                f.write(description)

            print(f"📄 Created → {person_name}")

        else:
            print(f"✔ Exists → {person_name}")

    print("✅ All missing details added")


if __name__ == "__main__":
    add_missing_details()