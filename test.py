import gspread      #High level api to operate on google sheets
from google.oauth2.service_account import Credentials
import streamlit as st
import random
import streamlit as st
import hmac

#st.write("Secrets available:",list(st.secrets["participant_pins"].keys()))

scopes = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]
if "gcp_service_account" in st.secrets:
    creds = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]),scopes = scopes)
else:
    creds = Credentials.from_service_account_file("credentials.json",scopes = scopes)           
client = gspread.authorize(creds)       #client authorization

sheets_id = "1qaWsqIZjAkcv0IQUksoqyWr8-kI2mDr2c-HmHB07qzc"
sheet = client.open_by_key(sheets_id)

worksheet = sheet.sheet1

st.title("Secret Santa")
st.success("Sucessfully connected to Google sheets ")

people = ["Jesh","Shreeja","Saru","Rabin","Anita","Dil","Kiara"]

# fails = 0
# for i in range(10000):
#     hat = people.copy()
#     random.shuffle(hat)
#     for giver, receiver in zip(people,hat):
#         if giver == receiver:
#             fails +=1
#             break

# print(f"A hat draw goes wrong {fails/10000:.0%} of the times")

couples = [("Jesh","Shreeja"),("Saru","Rabin"),("Anita","Dil")]
household= [("Anita","Kiara"),("Dil","Kiara")]

def allowed(giver,receiver):
    if giver == receiver:
        return False
    if (giver,receiver) in couples or (receiver,giver) in couples:
        return False
    if (giver,receiver) in household or (receiver,giver) in household:
        return False
    return True 

def draw():
    tries = 0
    while True:
        tries += 1
        hat = people.copy()
        random.shuffle(hat)
        pairs = list(zip(people,hat))
        good = True
        for giver,receiver in pairs:
            if not allowed(giver, receiver):
                good = False
        if good:
            return dict(pairs),tries


def save_matches(matches):
    # Clear old assignments
    worksheet.clear()

    # Add column headings
    worksheet.append_row(["Giver", "Receiver"])

    # Save new assignments
    rows = [
        [giver, receiver]
        for giver, receiver in matches.items()
    ]

    worksheet.append_rows(rows)


def load_matches():
    records = worksheet.get_all_records()

    matches = {
        row["Giver"]: row["Receiver"]
        for row in records
    }

    if set(matches.keys()) != set(people):
        raise ValueError("Participants do not match!")

    if set(matches.values()) != set(people):
        raise ValueError("Invalid receiver assignments!")

    for giver, receiver in matches.items():
        if not allowed(giver, receiver):
            raise ValueError("Invalid Secret Santa assignment!")

    return matches
        
st.title("Secret Santa")
st.write("Find out who you are buying a gift for and remember don't tell anyone!")

if st.button("Generate Secret Santa"):

    existing = worksheet.get_all_records()

    if existing:
        st.session_state.matches = load_matches()
        st.success("Existing Secret Santa assignments loaded!")

    else:
        matches, tries = draw()

        save_matches(matches)

        st.session_state.matches = matches

        st.success("Secret Santa successfully generated!")




if "matches" in st.session_state:
    if "selected_name" not in st.session_state:
        st.session_state.selected_name = None
    if "revealed" not in st.session_state:
        st.session_state.revealed= []

    if st.session_state.selected_name is None:

        giver = st.selectbox("What is your name",people)
        pin = st.text_input("Enter your private PIN",type ="password")

        #if st.button("Confirm my name"):
        #    st.session_state.selected_name = giver
        #    st.rerun()

    #else:
        #    giver = st.session_state.selected_name
        #    st.write(f"Your selected name:{giver}")
        #    if giver not in st.session_state.revealed:
        if st.button("Reveal my Match"):
            pin_data = st.secrets["participant_pins"]

            expected_pin = pin_data.get(giver)

            st.write("Selected participant:",giver)
            st.write("PIN found:",expected_pin is not None)
            if expected_pin is None or not hmac.compare_digest(
                str(pin),str(expected_pin)
            ):
                st.error("Incorrect PIN. Please try again.")
            else:
                try:
                    matches = load_matches()

                    receiver = matches[giver]

                    st.success(
                            f"Your Secret Santa match is: {receiver}"
                        )

                except Exception:
                    st.error("Could not find your assignment.")
