import pandas as pd
import streamlit as st

import ui
from database.database import get_decisions, init_db

ui.setup()
init_db()

st.header("Decision log")
st.caption("Every reviewer decision saved so far.")

saved = get_decisions()

if saved:
    log = pd.DataFrame(saved)

    with st.container(border=True):
        st.metric("Decisions saved", len(log))

    with st.container(border=True):
        st.dataframe(log, use_container_width=True, hide_index=True)
else:
    st.info("No decisions saved yet.")