"""Application services: the only layer the Streamlit app calls (Architecture doc, Section 4.4).

The app never imports the engine or storage. Services turn the form's plain values into
engine inputs, run the engine, save the result in SQLite and hand back plain data.
"""
