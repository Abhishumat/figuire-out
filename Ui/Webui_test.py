import streamlit as st

# 1. Add a title and some text
st.title("My First Streamlit App 🎈")
st.write("Welcome to my web UI! Streamlit makes this very easy.")

# 2. Add an input widget
name = st.text_input("What is your name?")

# 3. Add a slider
age = st.slider("How old are you?", min_value=0, max_value=100, value=25)

# 4. Add a button with logic
if st.button("Submit"):
    st.success(f"Hello {name}! You are {age} years old.")
    
# 5. You can even easily add charts or dataframes!
import pandas as pd
import numpy as np

st.subheader("Here is a random chart:")
chart_data = pd.DataFrame(np.random.randn(20, 3), columns=['A', 'B', 'C'])
st.line_chart(chart_data)

# Sidebar
st.sidebar.header("Settings")
theme = st.sidebar.selectbox("Choose Theme", ["Light", "Dark"])

# Columns
col1, col2 = st.columns(2)

with col1:
    st.header("Column 1")
    st.write("Content for the left side.")

with col2:
    st.header("Column 2")
    st.write("Content for the right side.")