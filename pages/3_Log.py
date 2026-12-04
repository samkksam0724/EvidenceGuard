import pandas as pd
import streamlit as st

import ui
from database.database import get_decisions, init_db

ui.setup()
init_db()

st.header("Decision log")

saved = get_decisions()
if saved:
    st.dataframe(pd.DataFrame(saved), use_container_width=True)
else:
    st.info("No decisions saved yet.")