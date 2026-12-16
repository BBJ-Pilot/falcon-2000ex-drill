import json
import os
import random
import streamlit as st

st.set_page_config(page_title="Falcon 2000EX Memory Items", layout="centered")

PROGRESS_FILE = "falcon_progress.json"

def load_checklists(filepath="falcon_memory_items.json"):
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)

def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()

def save_progress(mastered_set):
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(list(mastered_set)), f, indent=2)

checklists = load_checklists()

if "mastered" not in st.session_state:
    st.session_state.mastered = load_progress()
if "selected_id" not in st.session_state:
    st.session_state.selected_id = checklists[0]["id"]

st.sidebar.title("Falcon 2000EX Drill")
st.sidebar.metric(
    "Mastered Procedures",
    f"{len(st.session_state.mastered)} / {len(checklists)}",
)

categories = ["All Categories"] + sorted(
    list({c["category"] for c in checklists})
)
selected_cat = st.sidebar.selectbox("Filter by Category", categories)

filtered = [
    c
    for c in checklists
    if selected_cat == "All Categories" or c["category"] == selected_cat
]

filtered_ids = [c["id"] for c in filtered]
if st.session_state.selected_id not in filtered_ids:
    st.session_state.selected_id = filtered_ids[0]

if st.sidebar.button("🎲 Random Unmastered Drill", use_container_width=True):
    unmastered = [
        c["id"] for c in filtered if c["id"] not in st.session_state.mastered
    ]
    pool = unmastered if unmastered else filtered_ids
    choices = [
        cid for cid in pool if cid != st.session_state.selected_id
    ] or pool
    st.session_state.selected_id = random.choice(choices)
    st.rerun()

id_to_label = {
    c["id"]: (
        f"{'✅ ' if c['id'] in st.session_state.mastered else ''}{c['title']}"
    )
    for c in filtered
}
chosen_id = st.sidebar.selectbox(
    "Select Procedure",
    options=filtered_ids,
    index=filtered_ids.index(st.session_state.selected_id),
    format_func=lambda cid: id_to_label[cid],
)
st.session_state.selected_id = chosen_id
current = next(c for c in checklists if c["id"] == chosen_id)

state_key = f"options_{current['id']}"
if state_key not in st.session_state:
    st.session_state[state_key] = {}
    for idx, step in enumerate(current["steps"]):
        opts = [step["answer"]] + step["distractors"]
        random.shuffle(opts)
        st.session_state[state_key][idx] = ["-- Select --"] + opts

st.subheader(current["title"])
st.caption(f"Category: {current['category']}")

with st.form(key=f"form_{current['id']}"):
    user_selections = {}
    for idx, step in enumerate(current["steps"]):
        if "header" in step and step["header"]:
            st.markdown(f"**{step['header']}**")
        col1, col2 = st.columns([1.3, 1])
        with col1:
            st.markdown(f"**{idx + 1}. {step['prompt']}**")
        with col2:
            user_selections[idx] = st.selectbox(
                label=step["prompt"],
                options=st.session_state[state_key][idx],
                key=f"sel_{current['id']}_{idx}",
                label_visibility="collapsed",
            )

    submitted = st.form_submit_button(
        "Check Memory Item", use_container_width=True
    )

if submitted:
    score = 0
    total = len(current["steps"])
    st.divider()
    for idx, step in enumerate(current["steps"]):
        chosen = user_selections[idx]
        correct = step["answer"]
        if chosen == correct:
            score += 1
            st.success(f"**{step['prompt']}:** {correct}")
        else:
            st.error(
                f"**{step['prompt']}:** You selected `{chosen}` — Correct:"
                f" **{correct}**"
            )

    if score == total:
        st.session_state.mastered.add(current["id"])
        save_progress(st.session_state.mastered)
        st.balloons()
        st.success(f"100% ({score}/{total}) — Saved as Mastered!")
    else:
        st.session_state.mastered.discard(current["id"])
        save_progress(st.session_state.mastered)
        st.warning(f"Score: {score}/{total} — Review highlighted lines.")

if "notes" in current and current["notes"]:
    notes_md = "**Notes:**\n" + "\n".join([f"- {n}" for n in current["notes"]])
    st.info(notes_md)

col_a, col_b = st.columns(2)
with col_a:
    if st.button("Reshuffle Options", use_container_width=True):
        del st.session_state[state_key]
        st.rerun()
with col_b:
    if st.button("Reset Mastery Progress", use_container_width=True):
        st.session_state.mastered.clear()
        save_progress(st.session_state.mastered)
        st.rerun()
