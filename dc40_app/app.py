from datetime import date
import calendar
import streamlit as st
from database import init_db, create_poll, get_db, get_recent_polls #need? heck it just import why not. 

init_db()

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


# Current year, used to populate the dropdown. TODO: +8 
current_year = date.today().year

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
            st.session_state["latest_admin_token"] = admin_token #TODO why do i need this? ah. session state is for session memory. 

            st.success("does this work?")

            st.write("**Poll:**", title)
            st.write(
                "**Date:**",
                f"{start_date} to {end_date}"
            )
            st.write("**Poll ID:**", poll_id) #TODO: WHY GOT 2 OMGAHHHHH
            st.write("**Poll ID:**", poll_id)

        except Exception as error:
            st.error(f"Jialat: {error}")

st.divider()
st.subheader("twest")

# try: 
polls = get_recent_polls(1)
# except:
    # print("NO")

if polls:
    st.dataframe(
        polls,
        width=True,
        hide_index=True
    )
else:
    st.info("No polls have been created yet.")
