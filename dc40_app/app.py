import calendar
import streamlit as st
import os
import secrets
from datetime import date, timedelta
from database import (
    init_db,
    get_db,
    create_poll,
    # get_recent_polls,
    get_poll_details,
    get_response,
    save_response,
    update_date_status, 
    poll_name_exists, 
    get_admin_availability,
    verify_admin_token, 
    get_poll_for_admin

)
from urllib.parse import urlencode

#====== initial inits and declarations of vars =======
# st.session_state.clear()
init_db()

BASE_URL = os.getenv(
    "APP_BASE_URL",
    "https://dc40scheduler.streamlit.app"
).rstrip("/")

# TODO: +8
current_year = date.today().year

#FRONT END SHIT MUDDA FUCKING HECK WTS IS THIS I HATE THIS. 
# At dawn we organise. 

#====== the browser page settings eh =======
st.set_page_config(
    page_title="DC40 yada yada copywritee lateeeeerrrr",
    page_icon="📅", #oooooh emojis! sah coot. 
    layout="centered"
)



st.title("🎲 DC40 yada yada copywritee lateeeeerrr 🎲")
st.write("Behold the Puns")

# ==================================== URL WITH POLL_ID ===========================================
# Read the poll ID from the URL. Cool you can just use this funct.
poll_id = st.query_params.get("poll") #is this the right way to do this? hmm. huh. it is. 

try: 
    admin_token = st.query_params.get("admin")  
except: 
    admin_token = None

#logic for admin page
if poll_id and admin_token:

    conn = get_db()

    try:
        row = conn.execute(
            """
            SELECT *
            FROM polls
            WHERE id = ?
            """,
            (poll_id,)
        ).fetchone()

        poll = dict(row) if row else None

    finally:
        conn.close()

    if poll is None:
        st.error("Where is poll? he must be lost and hungry.")
        st.stop()

    if not verify_admin_token(poll, admin_token):
        st.error("where is admin? he must be lost and hungry.")
        st.stop()

    # STOP: ADMIN POLL LOOKUP AND TOKEN VERIFICATION

    # ========================================================
    # START: ADMIN HEATMAP PAGE
    # ========================================================

    st.title("LETS FIND A DATE")
    st.header(poll["title"])

    # date setup also needed on user page. move into a shared helper function.

    start_date = date.fromisoformat(poll["start_date"])
    end_date = date.fromisoformat(poll["end_date"])


    if poll["closed"]:
        st.warning("This poll is closed.")

    summary = get_admin_availability(
        poll_id,
        start_date,
        end_date
    )

    total_participants = summary[start_date.isoformat()]["total"]

    st.write(f"no. of participants: {total_participants}")

    # STOP: ADMIN DATABASE SUMMARY

    st.divider()
    st.subheader("When is the next sesh?!")

    st.write(
        "🟢 YAY EVERYONE CAN! | "
        "🟠 less than half cannot"
    )

    # cal generation. move into a shared helper function.

    year = start_date.year
    month = start_date.month

    first_weekday, number_of_days = calendar.monthrange(year, month)

    calendar_cells = [None] * first_weekday

    for day_number in range(1, number_of_days + 1):

        current_date = date(year, month, day_number)

        if start_date <= current_date <= end_date:
            calendar_cells.append(current_date)
        else:
            calendar_cells.append(None)

    while len(calendar_cells) % 7 != 0:
        calendar_cells.append(None)


    # cal display. move into a shared helper function.

    weekdays = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    weekday_columns = st.columns(7)

    for column, weekday in zip(weekday_columns, weekdays):
        column.markdown(f"**{weekday}**")

    # CSS styling for the calendar dates.
    # START: CALENDAR CSS
    st.markdown(
        """
        <style>
        div[data-testid="stButton"] button {
            min-height: 42px;
        }
        </style>
        """,
        unsafe_allow_html=True
    )
    # STOP: CALENDAR CSS

    for week_start in range(0, len(calendar_cells), 7):

        week = calendar_cells[week_start:week_start + 7]
        columns = st.columns(7)

        for column, calendar_date in zip(columns, week):

            if calendar_date is None:
                column.write("")
                continue

            date_string = calendar_date.isoformat()
            day_summary = summary[date_string]

            cannot_count = day_summary["cannot_count"]
            mebs_count = day_summary["mebs_count"]
            total = day_summary["total"]

            # Determine the calendar colour.
            if total == 0:
                colour = None

            elif cannot_count == 0 and mebs_count == 0:
                colour = "🟢"

            elif 0 < cannot_count < total / 2:
                colour = "🟠"

            else:
                colour = None

            # Display a coloured marker beside the date.
            # No hover information is provided.
            if colour:
                button_label = f"{colour} {calendar_date.day}"
            else:
                button_label = str(calendar_date.day)

            if column.button(
                button_label,
                key=f"admin_date_{poll_id}_{date_string}",
                use_container_width=True
            ):
                st.session_state[
                    f"admin_selected_date_{poll_id}"
                ] = date_string

    selected_date = st.session_state.get(
        f"admin_selected_date_{poll_id}"
    )

    if selected_date:

        st.divider()

        selected_date_object = date.fromisoformat(selected_date)

        st.subheader(
            selected_date_object.strftime("%A, %d %B %Y")
        )

        day_summary = summary[selected_date]

        can_column, mebs_column, cannot_column = (
            st.columns(3)
        )

        with can_column:

            st.markdown("### 🟢 can")
            st.write(f"**{day_summary['can_count']}**")

            if day_summary["can"]:
                for alias in day_summary["can"]:
                    st.write(f"- {alias}")
            else:
                st.write("None")

        with mebs_column:

            st.markdown("### 🟡 mebs")
            st.write(f"**{day_summary['mebs_count']}**")

            if day_summary["mebs"]:
                for alias in day_summary["mebs"]:
                    st.write(f"- {alias}")
            else:
                st.write("None")

        with cannot_column:

            st.markdown("### 🔴 cannot")
            st.write(f"**{day_summary['cannot_count']}**")

            if day_summary["cannot"]:
                for alias in day_summary["cannot"]:
                    st.write(f"- {alias}")
            else:
                st.write("None")

    st.divider()

    st.caption(f"Poll created: {poll['created_at']}")
    st.caption(f"Poll expires: {poll['expires_at']}")

    st.stop()


#if url has poll_id-- show new page. 
elif poll_id:

    # to turn this into a funct. 
    poll = get_poll_details(poll_id)
    start_date = date.fromisoformat(poll["start_date"])
    end_date = date.fromisoformat(poll["end_date"])
    # period_date = date(start_date.year, start_date.month, 1)
    year = start_date.year
    month = start_date.month

    # see what status of poll id. Error handle. 
    
    if poll is None:
        st.error("Nope. Poll ain't in the clouds. ☁️")
        st.stop()

    st.title(poll["title"])
    st.write(
        f"the month you requested, o' Great One: {calendar.month_name[month]} {year}"
    ) 

# ==================================== URL WITH POLL_ID ROUTING LOGIC ===========================================
    if poll["closed"]:
        st.warning("Too bad, this poll orh orh already.")
        st.stop()

    else: 
        st.success("Lai, let's do this.")
        st.subheader("time for you to fill in form")

        token_key = f"participant_token_{poll_id}"

        if token_key not in st.session_state:
            st.session_state[token_key] = secrets.token_urlsafe(32)

        participant_token = st.session_state[token_key]

        # existing_response, existing_availability = get_response(
        # poll_id,
        # participant_token
        # )
        
        # default_alias = (
        # existing_response["alias"]
        # if existing_response
        # else ""
        # )

        alias = st.text_input(
            "Who art thoust?",
            placeholder="NJAELF!",
            key=f"alias_{poll_id}"
        )
        
        st.write("Welcome, dear ", alias)

        #Add button to submit
        st.divider()

        # create indicators. 
        st.subheader("red orange greens")

        selected_status = st.pills(
            "choose option, then mark date. Test if this is the best way of doing this? ugh why won't the calendar function WORK. then i don't have to CODE IT ALL. STOOPID STREAMLIT. UGH",
            ["can", "mebs"],
            selection_mode = "single",
            key=f"status_{poll_id}"
        )

        # check status from session state incase its a case of the updates.
        state_key = f"availability_{poll_id}"
        selections = st.session_state.get(state_key, {})

        #HOLY SHIT YOU CAN USE EMOJIS. OHKAY. LETS USE THEM ON THE CAL. 
        status_symbols = {
            "can": "🟢",
            # "cannot": "🔴",
            "mebs": "🟡"
        }

        st.caption(
        "click once to apply, twice to remove.... i think?"
        )
        # Generate the months covered by the poll

        #what are these var names. CHANGE. 
        # while period_date <= end_date:
            
        st.subheader(
            f"{calendar.month_name[month]} {year}"
        )

#============================ create calendar ============================== How does cal creation logic work? 
        
        weekday_columns = st.columns(7)
        days_of_week = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        #JEEEEZ OKAY THINK OF LOGIC. 7 cols. then we have one day each
        for column, weekday in zip(
            weekday_columns,
            days_of_week
        ):
            with column:
                st.write(weekday)

        # date handling: find first day of month and number of days in that month. 
        first_weekday, number_of_days = calendar.monthrange(
            year, month
        )
        #st.write(first_weekday, number_of_days)

        # creat empty days before first day. start by creating a list of all empty days before the first weekday. 
        cells = [None] * first_weekday

        #then the rest. 
        for day_number in range(1, number_of_days + 1):
            # st.write(day_number)
            current_date = date(year, month, day_number)
            cells.append(current_date)

            # # if current_date between start and end date then append to cells. else, none. 
            # if start_date <= current_date <= end_date:
            #     cells.append(current_date)
            # else:
            #     cells.append(None)

        # give empty cells at end of month. WTF would this logic be? 
        # i want to fill in all days in a 7*x grid. oh, check if cells are divisible by 7, else append none. LOOP TIME. 
        while len(cells) % 7 != 0:
            cells.append(None)
        
        #start for loop to show all numbers within the month, in a 7 day grid. 
        for start in range(0, len(cells), 7):
            week = cells[start:start + 7]
            columns = st.columns(7)

            for column, calendar_date in zip(columns, week):
                with column:
                    if calendar_date is None:
                        st.write(" ")
                        continue

                    date_string = calendar_date.isoformat()
                    current_status = selections.get(date_string)
                    symbol = status_symbols.get(current_status, "🔴")

                    st.button(
                        f"{calendar_date.day} {symbol}",
                        key=f"date_{poll_id}_{date_string}",
                        use_container_width=True,
                        on_click=update_date_status,
                        args=(
                            poll_id,
                            date_string,
                            selected_status
                        )
                    )

        selections = st.session_state.get(
            f"availability_{poll_id}",
            {}
            )

        can_dates = [
            day for day, status in selections.items()
            if status == "can"
        ]

        # cannot_dates = [
        #     day for day, status in selections.items()
        #     if status == "cannot"
        # ]

        mebs_dates = [
            day for day, status in selections.items()
            if status == "mebs"
        ]

        st.divider()
        st.subheader("Check your working pls.")

        col1, col2 = st.columns(2)
        with col1: 
            st.write("🟢 can")
            st.write(", ".join(can_dates) or "None")

        # st.write("🔴 cannot")
        # st.write(", ".join(cannot_dates) or "None")
        with col2: 
            st.write("🟡 mebs")
            st.write(", ".join(mebs_dates) or "None")

        if st.button(
            "Confirm + chop",
            type="primary",
            use_container_width=False
        ):
            if not alias.strip():
                st.error("dun be naughty tell me who you are.")

            else:
                try:
                    save_response(
                        poll_id=poll_id,
                        participant_token=participant_token,
                        alias=alias.strip(),
                        availability=selections
                    )

                    st.success(
                        "set. no takebacksies. (no, really, i haven't coded that part yet.)"
                    )

                    # st.rerun()

                except Exception as error:
                    st.error(
                        f"Nat 1 rolled: {error}"
                    )

    st.divider()
    st.stop()





# ======================================= POLL CREATION FORM ========================================
#TODO: NEEDS IFS TO MAKE DISAPPEAR FROM USER FORM. AAAAAAAAAAAA
# st.session_state.clear()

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

    

#=========================================POLL CREATION FORM SUBMITTED ==================================
if submitted:
    st.write("Form submitted:", submitted)
    clean_title = title.strip()

    if not title.strip():
        st.error("if this error msg works: eh... you...neh put title. my system aint smart enough to come up with one for ya...yet.")

    elif poll_name_exists(clean_title):
        st.error(
            "⛔ you wouldn't give your children the same name."
            "choose another name for this poor poll.⛔"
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
#====================================DISPLAY URLS CREATED BY FORM =====================================
            st.success(f"YAYYY!   \n Poll created: {title}")
            st.write(
                "User URL:", user_url, "  \n",
                "Admin URL (Do not share):", admin_url, "  \n", 
                "Poll ID: ", poll_id
                )

        except Exception as error:
            st.error(f"Nat 1 rolled: {error}")
 


