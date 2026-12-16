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
    update_date_status, 
    poll_name_exists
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

    start_date = date.fromisoformat(poll["start_date"])
    end_date = date.fromisoformat(poll["end_date"])
    current_month = date(start_date.year, start_date.month, 1)

    st.title(poll["title"])
    st.write(
        f"the dates you requested, o' Great One: {current_month }"
    ) 
    
    if poll["closed"]:
        st.warning("Too bad, this poll orh orh already.")
        st.stop()

    
    else: 
        st.success("Lai, let's do this.")
        st.subheader("time for you to fill in form")

        alias = st.text_input(
            "Who art thoust?",
            placeholder="NJAELF!",
            key=f"alias_{poll_id}"
        )
        #Add button to submit
        st.divider()

        # Select the status to apply to calendar dates
        st.subheader("red orange greens")

        selected_status = st.radio(
            "choose option, then mark date",
            options=["can", "cannot", "mebs"],
            horizontal=True,
            key=f"status_{poll_id}"
        )

        # check status from session state incase its a case of the updates.
        state_key = f"availability_{poll_id}"
        selections = st.session_state.get(state_key, {})

        #HOLY SHIT YOU CAN USE EMOJIS
        status_symbols = {
            "can": "🟢",
            "cannot": "🔴",
            "mebs": "🟡"
        }

        st.caption(
            "click once for apply, twice for nah mate. wtf am i saying"
        )

        #what are these var names
        while current_month <= end_date:
            year = current_month.year
            month = current_month.month

            st.subheader(
                f"{calendar.month_name[month]} {year}"
            )

            # create calendar. stupid cal cannot work. 
            weekday_columns = st.columns(7)
            #JEEEEZ OKAY THINK OF LOGIC. 7 cols. then we have one day each. ah. zip time. 
            for column, weekday in zip(
                weekday_columns,
                ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            ):
                with column:
                    st.write(weekday) #Caption? write? 

            # date handling: find first day of month. then 
            first_weekday, number_of_days = calendar.monthrange(
                year, month
            )

            # empty days before first day. 
            cells = [None] * first_weekday

            # ======================================= STOPPED HERE=========================================




#TODO: NEEDS IFS TO MAKE DISAPPEAR FROM USER FORM. AAAAAAAAAAAA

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
    clean_title = title.strip()

    if not title.strip():
        st.error("if this error msg works: eh... you...neh put title. my system aint smart enough to come up with one for ya...yet.")

    elif poll_name_exists(clean_title):
        st.error(
            "have some originality "
            "choose another name for this poor poll."
        )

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

            st.success(f"YAYYY!   \n Poll created: {title}")
            st.write(
                "User URL:", user_url, "  \n",
                "Admin URL (Do not share):", admin_url, "  \n", 
                "Poll ID: ", poll_id
                )

        except Exception as error:
            st.error(f"Something went wrong: {error}")
 


