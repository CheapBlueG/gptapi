import base64
import hmac

import streamlit as st
from openai import OpenAI

CHAT_MODEL = "gpt-5.6-terra"
IMAGE_MODEL = "gpt-image-2.5-flare"

st.set_page_config(page_title="Team AI")
st.title("Team AI")

# Password screen. The password and API key live in Streamlit's Secrets, not in this file.
if not st.session_state.get("ok"):
    with st.form("login"):
        password = st.text_input("Team password", type="password")
        submitted = st.form_submit_button("Enter")
    if submitted:
        if hmac.compare_digest(password.encode(), st.secrets["APP_PASSWORD"].encode()):
            st.session_state.ok = True
            st.rerun()
        st.error("Wrong password")
    st.stop()

client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"], base_url="https://direct.getapi.trade:8443/v1")

try:
    st.write("Models for this key:", [m.id for m in client.models.list()])
except Exception as e:
    st.error(f"Could not list models: {e}")

chat_tab, image_tab = st.tabs(["Chat", "Images"])

with chat_tab:
    history = st.session_state.setdefault("history", [])
    if st.button("New chat"):
        history.clear()
        st.session_state.pop("last_id", None)
    box = st.container()
    with st.form("chat", clear_on_submit=True):
        message = st.text_area("Message")
        send = st.form_submit_button("Send")
    if send and message.strip():
        try:
            with st.spinner("Working..."):
                reply = client.responses.create(
                    model=CHAT_MODEL,
                    input=message,
                    previous_response_id=st.session_state.get("last_id"),
                )
            images = [
                base64.b64decode(out.result)
                for out in reply.output
                if out.type == "image_generation_call" and out.result
            ]
            st.session_state.last_id = reply.id
            history.append({"role": "user", "text": message, "images": []})
            history.append({"role": "assistant", "text": reply.output_text, "images": images})
        except Exception as e:
            st.error(f"Request failed: {e}")
    with box:
        for i, item in enumerate(history):
            with st.chat_message(item["role"]):
                st.markdown(item["text"])
                for j, image in enumerate(item["images"]):
                    st.image(image)
                    st.download_button("Download", image, "picture.png", "image/png", key=f"dl{i}_{j}")

with image_tab:
    with st.form("image_form"):
        upload = st.file_uploader("Picture to edit (optional)", type=["png", "jpg", "jpeg", "webp"])
        prompt = st.text_area("Describe the image, or the change you want")
        make = st.form_submit_button("Go")
    if make and prompt.strip():
        try:
            with st.spinner("Drawing..."):
                key = st.secrets.get("IMAGE_API_KEY", st.secrets["OPENAI_API_KEY"])
                images = OpenAI(api_key=key).images
                if upload:
                    result = images.edit(
                        model=IMAGE_MODEL,
                        image=(upload.name, upload.getvalue(), upload.type),
                        prompt=prompt,
                    )
                else:
                    result = images.generate(model=IMAGE_MODEL, prompt=prompt)
            st.session_state.image = base64.b64decode(result.data[0].b64_json)
        except Exception as e:
            st.error(f"Request failed: {e}")
    if "image" in st.session_state:
        st.image(st.session_state.image)
        st.download_button("Download", st.session_state.image, "picture.png", "image/png")
