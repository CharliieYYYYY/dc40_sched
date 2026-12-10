import calendar
import streamlit as st
import os
import secrets
from datetime import date, timedelta
from database import (
    init_db,
    create_poll,
    # get_recent_polls,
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

# TODO: +8
current_year = date.today().year

#FRONT END SHIT MUDDA FUCKING HECK WTS IS THIS I HATE THIS. 

#====== the browser page thingy eh =======
st.set_page_config(
    page_title="DC40 yada yada copywritee lateeeeerrrr",
    page_icon="📅", #oooooh emojis! sah coot. 
    layout="centered"
)

#big letters
st.title("🎲 DC40 yada yada copywritee lateeeeerrr 🎲")
st.write("Behold the Puns")

# Check if this is a 
# Read the poll ID from the URL
poll_id = st.query_params.get("poll") #is this the right way to do this? hmm. huh. it is. 

#if url has poll_id-- show new page. 
if poll_id:
    poll = get_poll_details(poll_id)

    # see what status of poll id. Error handle. 
    
    if poll is None:
        st.error("Nope. Poll ain't in the clouds. ☁️")
        st.stop()

    st.title(poll["title"])
    st.write(
        f"the dates you requested, o' Great One: {poll['start_date']} to {poll['end_date']}"
    )

    start_date = date.fromisoformat(poll["start_date"])
    end_date = date.fromisoformat(poll["end_date"])

    
    if poll["closed"]:
        st.warning("Too bad, this poll orh orh already.")
        st.stop()

    # ======================================= STOPPED HERE=========================================
    else: #NO THIS IS SO DUMB. WTF. Did i write this unconscious lol. what. 
        st.success("Lai, let's do this.")
        #Check if user has had a session. hang on-- this doenst differentiate between users. 
        token_key = f"user_token_{poll_id}"

        if token_key not in st.session_state:
            st.session_state[token_key] = secrets.token_urlsafe(32)

        user_token = st.session_state[token_key]
        existing_response, existing_availability = get_response(
        poll_id,
        user_token
        )

        #???????
        default_alias = (
        existing_response["alias"]
        if existing_response
        else ""
    )


        dates = []
        current_date = start_date

        while current_date <= end_date:
            dates.append(current_date)
            current_date += timedelta(days=1)

        status_options = [
            "Available",
            "Unavailable",
            "Undecided"
        ]

        status_values = {
            "Available": "available",
            "Unavailable": "unavailable",
            "Undecided": "undecided"
        }

        st.subheader("WHEN WHEN WHEN")

        with st.form("user_response_form"):
            alias = st.text_input(
                "Knock knock. Who dere?",
                value=default_alias,
                placeholder="e.g. NJAelf!"
            )

            st.write("WHENNNNNNNNNNNNNN")

            selected_availability = {}

            for selected_date in dates:
                date_string = selected_date.isoformat()

                existing_status = existing_availability.get(
                    date_string,
                    "undecided"
                )
            ###DUMB DUMB DUMB DUMBBBBBB###
                default_status = {
                    "available": "Available",
                    "unavailable": "Unavailable",
                    "undecided": "Undecided"
                }.get(existing_status, "Undecided")

                selected_status = st.selectbox(
                    selected_date.strftime("%A, %d %B %Y"),
                    options=status_options,
                    index=status_options.index(default_status),
                    key=f"availability_{date_string}"
                )

                selected_availability[date_string] = (
                    status_values[selected_status]
                )

            submitted = st.form_submit_button(
                "COMMITTING.",
                type="primary",
                # use_container_width=True
            )

            ### DUMB DUMB DUMB ###

        if submitted:
            if not alias.strip():
                st.error("WHO 👏🏽 IS 👏🏽 YOUR 👏🏽 CHARACTER?!")
            else:
                try:
                    save_response(
                        poll_id=poll_id,
                        user_token=user_token,
                        alias=alias.strip(),
                        availability=selected_availability
                    )

                    st.success("KTHX.")
                    st.rerun()

                except Exception as error:
                    st.error(f"Ehh, cannot leh. why: {error}")

        if existing_response:
            st.caption(
                f"YOU SHALL NOT PASS...as a mimic, {existing_response['alias']}. "
                "use your CORRECC CHARACTER name."
            )

        st.stop()



#WHY WONT THE DOCUMENTATION WORK FUCKING SHITBALLS TODO SOMETHINGGGG UGH GET IT FUCKING WORKING.
#WHERE IS THIS. IF ITS NOT ON THE PAGE WHY AM I ASKED TO DO THIS.
#oh its just my form name. boring. 
with st.form("POLL CREATION FORM"):

    st.subheader("📆 Ah, pray tell, when art thoust free? Speak now or forever hold thy peace 📆")

    title = st.text_input(
        "What would you like people to sign up for?",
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


    else:
        month_number = list(calendar.month_name).index(
            selected_month
        )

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

            # Waht does session state do? it remains a mystery. why did the docs ask me to put it in? also a mystery.TODO: Find out. 
            st.session_state["latest_created_poll"] = {
                "title": title.strip(),
                "poll_id": poll_id,
                "user_url": user_url,
                "admin_url": admin_url,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            }

            #TODO: UGH HIERARCHY OF WORDS. fix. FIXED. 
            st.success(f"YAYYY!   \n Poll created: {title}")
            st.write(
                "User URL:", user_url, "  \n",
                "Admin URL (Do not share):", admin_url, "  \n", 
                "Poll ID: ", poll_id
                )

        except Exception as error:
            st.error(f"Something went wrong: {error}")
 


