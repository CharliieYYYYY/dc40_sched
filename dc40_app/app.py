import calendar
import streamlit as st
import os
import secrets
from datetime import date, timedelta
from database import (
    init_db,
    create_poll,
    get_recent_polls,
    get_poll_details,
    get_response,
    save_response,
)
from urllib.parse import urlencode

#====== initial inits and declarations of vars =======

init_db()

BASE_URL = os.getenv(
    "APP_BASE_URL",
    "http://localhost:8501"
).rstrip("/")


# Current year, used to populate the dropdown. TODO: +8
current_year = date.today().year

#FRONT END SHIT MUDDA FUCKING HECK WTS IS THIS I HATE THIS. 

#the browser page thingy eh
st.set_page_config(
    page_title="DC40 copywritee lateeeeerrrrrrfjdksal;fjds;al",
    page_icon="📅", #oooooh emojis! sah coot. 
    layout="centered"
)

#big letters
st.title("DC40 copywritee lateeeeerrrrrrfjdksal;fjds;al")
st.write("Behold the Puns")
 

#WHY WONT THE DOCUMENTATION WORK FUCKING SHITBALLS TODO SOMETHINGGGG UGH GET IT FUCKING WORKING.
#WHERE IS THIS. IF ITS NOT ON THE PAGE WHY AM I ASKED TO DO THIS.
#oh its just my form name. boring. 
with st.form("MASTER FORM"):

    st.subheader("Ah, pray tell, when art thoust free? Speak now or forever hold thy peace")

    title = st.text_input(
        "How do front enders do and write all these",
        placeholder="e.g. TPK TIME"
    )

    col1, col2 = st.columns(2)

    with col1:
        selected_month = st.selectbox(
            "1 year has 12 of these",
            options=list(calendar.month_name)[1:],
            index=date.today().month - 1
        )

    with col2:
        selected_year = st.selectbox(
            "1 year has.... 1 of these.",
            options=list(range(current_year, current_year + 2)),
            index=0
        )

    submitted = st.form_submit_button(
        "i cast press button",
        type="primary"
        # width=True
    )



if submitted:

    if not title.strip():
        st.error("if this error msg works: eh... you...neh put title. my system aint smart enough to come up with one for ya...yet.")

    #!!!!!!!!! DO A DUPLICATION CHECK. !!!!!!!!!!

    else:
        # Convert the selected month name into a number.
        month_number = list(calendar.month_name).index(
            selected_month
        )

        # Determine the first and last dates of the month.
        start_date = date(
            selected_year,
            month_number,
            1
        )

        last_day = calendar.monthrange(
            selected_year,
            month_number
        )[1]

        end_date = date(
            selected_year,
            month_number,
            last_day
        )


        try:
            poll_id, admin_token = create_poll(
                title=title.strip(),
                start_date=start_date,
                end_date=end_date
            )

            # ====== URL CONSTUCTRION TIME ======
            user_query = urlencode({"poll":poll_id})
            user_url = f"{BASE_URL}/?{user_query}"

            admin_query = urlencode({
                "poll": poll_id,
                "admin":admin_token
            })
            admin_url = f"{BASE_URL}/?{admin_query}"

            # Retain the generated links across Streamlit reruns.
            st.session_state["latest_created_poll"] = {
                "title": title.strip(),
                "poll_id": poll_id,
                "user_url": user_url,
                "admin_url": admin_url,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            }

            #TODO: UGH HIERARCHY OF WORDS. fix. 
            st.success("YAYYY!")
            st.write(
                "Poll:", title,
                "User URL:", user_url,
                "Admin URL (Do not share):", admin_url
                )

        except Exception as error:
            st.error(f"Something went wrong: {error}")
 

st.divider()
st.subheader("twest")

# try: 
polls = get_recent_polls(1)
# except:
    # print("NO")

if polls:
    st.dataframe(
        polls,
        hide_index=True
    )
else:
    st.info("No polls have been created yet.")
