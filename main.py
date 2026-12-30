import json

import ollama
import pandas as pd
import streamlit as st

import learning_db
from rag import (
    EMBEDDING_MODEL,
    get_collection,
    index_archive,
    index_document,
    retrieve_chunks,
)


DEMO_USERNAME = "demo"
DEMO_PASSWORD = "demo"
CONCISE_INSTRUCTION = (
    "Respond concisely and directly. Give only specific information requested "
    "by the prompt. Do not use preambles, filler, repetition, or unnecessary "
    "background. Use short bullets or a short heading only when they improve clarity."
)


def setup_page() -> None:
    st.set_page_config(page_title="Personalized AI Tutor", page_icon="🎓", layout="wide")
    st.markdown(
        """
        <style>
        .block-container { max-width: 1100px; padding-top: 2rem; }
        [data-testid="stChatMessage"] { border-radius: 16px; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def initialize_state() -> None:
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "username" not in st.session_state:
        st.session_state.username = ""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "practice_question" not in st.session_state:
        st.session_state.practice_question = ""
    if "practice_reference" not in st.session_state:
        st.session_state.practice_reference = ""
    if "practice_questions" not in st.session_state:
        st.session_state.practice_questions = []
    if "practice_references" not in st.session_state:
        st.session_state.practice_references = []


def get_demo_credentials() -> tuple[str, str]:
    try:
        auth_config = st.secrets["demo_auth"]
        return str(auth_config["username"]), str(auth_config["password"])
    except Exception:
        return DEMO_USERNAME, DEMO_PASSWORD


def show_login() -> None:
    st.title("🎓 Personalized AI Tutor")
    st.write("Sign in to start learning.")
    expected_username, expected_password = get_demo_credentials()
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", use_container_width=True)
    if submitted:
        if username == expected_username and password == expected_password:
            st.session_state.authenticated = True
            st.session_state.username = username
            st.rerun()
        else:
            st.error("Invalid username or password.")


def show_settings() -> str:
    with st.sidebar:
        st.title("Tutor settings")
        model = st.selectbox(
            "Ollama model",
            ("qwen2.5:0.5b", "qwen2.5:1.5b", "qwen3:4b"),
            index=2,
            help="0.5B is fastest for short answers; 1.5B is slower but more reliable for structured practice.",
        )
        st.divider()
        uploaded_file = st.file_uploader(
            "Upload learning material",
            type=["docx", "pdf", "xlsx", "xls", "zip"],
        )
        if uploaded_file and st.button("Index document", use_container_width=True):
            with st.spinner("Extracting and indexing document..."):
                try:
                    if uploaded_file.name.lower().endswith(".zip"):
                        chunk_count, supported, skipped = index_archive(
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                        )
                        st.success(
                            f"Indexed {chunk_count} chunks from {len(supported)} ZIP files."
                        )
                        st.caption("Indexed: " + ", ".join(supported))
                        if skipped:
                            st.caption("Skipped: " + ", ".join(skipped))
                    else:
                        chunk_count = index_document(
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                        )
                        st.success(f"Indexed {chunk_count} chunks.")
                except (ValueError, OSError) as exc:
                    st.error(str(exc))
        st.caption(f"Indexed chunks: {get_collection().count()}")
        st.caption(f"Embedding model: {EMBEDDING_MODEL}")
        if st.button("Clear chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()
        st.divider()
        st.caption(f"Signed in as {st.session_state.username}")
        if st.button("Sign out", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.username = ""
            st.session_state.messages = []
            st.rerun()
    return model


def document_context(prompt: str) -> tuple[str, str]:
    collection = get_collection()
    if not collection.count():
        return "", ""
    matches = retrieve_chunks(prompt)
    context = "\n\n".join(
        f"[Source: {metadata['source']}, chunk {metadata['chunk']}]\n{document}"
        for document, metadata in matches
    )
    sources = ", ".join(
        dict.fromkeys(
            f"{metadata['source']} (chunk {metadata['chunk']})"
            for _, metadata in matches
        )
    )
    return context, sources


def ollama_text(
    model: str,
    system: str,
    prompt: str,
    num_predict: int = 700,
    json_output: bool = False,
) -> str:
    # /no_think keeps Qwen3 from spending the response time in hidden reasoning.
    qwen_instruction = " /no_think" if model.lower().startswith("qwen3") else ""
    request = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": f"{CONCISE_INSTRUCTION} {system}{qwen_instruction}",
            },
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "think": False if model.lower().startswith("qwen3") else None,
        # Limit context and output tokens so local answers finish sooner.
        "options": {
            "num_predict": min(num_predict, 160),
            "num_ctx": 2048,
            "temperature": 0.2,
        },
        "keep_alive": "30m",
    }
    if json_output:
        request["format"] = "json"
    response = ollama.chat(**request)
    return response.message.content


def ollama_stream_text(
    model: str,
    system: str,
    prompt: str,
    placeholder,
    num_predict: int = 700,
) -> str:
    qwen_instruction = " /no_think" if model.lower().startswith("qwen3") else ""
    chunks = ollama.chat(
        model=model,
        messages=[
            {
                "role": "system",
                "content": f"{CONCISE_INSTRUCTION} {system}{qwen_instruction}",
            },
            {"role": "user", "content": prompt},
        ],
        stream=True,
        think=False if model.lower().startswith("qwen3") else None,
        options={
            "num_predict": min(num_predict, 160),
            "num_ctx": 2048,
            "temperature": 0.2,
        },
        keep_alive="30m",
    )

    answer = ""
    for chunk in chunks:
        answer += chunk.message.content or ""
        placeholder.markdown(answer + ("▌" if answer else ""))
    placeholder.markdown(answer)
    return answer


def show_profile() -> None:
    st.subheader("Learner profile")
    profile = learning_db.get_profile(st.session_state.username)
    with st.form("learner_profile"):
        name = st.text_input("Name", value=profile["name"] if profile else "")
        age = st.number_input(
            "Age",
            min_value=5,
            max_value=100,
            value=int(profile["age"] or 12) if profile else 12,
        )
        grade = st.text_input("Grade / level", value=profile["grade"] if profile else "")
        goal = st.text_area("Learning goal", value=profile["goal"] if profile else "")
        save = st.form_submit_button("Save profile", use_container_width=True)
    if save:
        if not name.strip():
            st.error("Name is required.")
        else:
            learning_db.save_profile(
                st.session_state.username,
                name.strip(),
                int(age),
                grade.strip(),
                goal.strip(),
            )
            st.success("Profile saved.")


def show_learning(model: str) -> None:
    st.subheader("Learning")
    subject = st.text_input("Subject", key="subject")
    topic = st.text_input("Topic", key="topic")

    if st.button("Explain concept", use_container_width=True):
        if not subject.strip() or not topic.strip():
            st.error("Enter both subject and topic.")
        else:
            context, sources = document_context(f"{subject} {topic}")
            if not context:
                st.warning("Upload and index learning material before requesting an explanation.")
            else:
                output = st.empty()
                ollama_stream_text(
                    model,
                    "Teach clearly using only the supplied learning material. "
                    "Use simple language, examples, and identify when the material is insufficient.",
                    f"Learning material:\n{context}\n\nSubject: {subject}\nTopic: {topic}\n"
                    "Explain the concept, give one example, and list key points.",
                    output,
                )
                st.caption(f"Sources: {sources}")

    st.divider()
    st.markdown("**Need help?**")
    hint_topic = st.text_input("Ask for a hint or explanation", key="hint_request")
    if st.button("Get hint", use_container_width=True) and hint_topic:
        context, sources = document_context(hint_topic)
        if not context:
            st.warning("Upload and index learning material first.")
        else:
            output = st.empty()
            ollama_stream_text(
                model,
                "Give a useful hint without revealing the complete answer.",
                f"Learning material:\n{context}\n\nStudent request: {hint_topic}",
                output,
            )
            st.caption(f"Sources: {sources}")


def extract_json(text: str) -> dict:
    text = text.strip()
    candidates = [text]

    if "{" in text:
        candidates.append(text[text.find("{") :])
    if "```" in text:
        for block in text.split("```"):
            if "{" in block:
                candidates.append(block[block.find("{") :])

    for candidate in candidates:
        candidate = candidate.strip()
        if candidate.startswith("{"):
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass

        depth = 0
        in_string = False
        escaped = False
        end = -1
        for index, char in enumerate(candidate):
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
            elif char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    end = index + 1
                    break
        if end > 0:
            try:
                parsed = json.loads(candidate[:end])
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass

    raise ValueError(
        "The model did not return valid JSON. Try 1.5B or 4B, or retry."
    )


def show_practice(model: str) -> None:
    st.subheader("Practice")
    subject = st.text_input("Practice subject", key="practice_subject")
    topic = st.text_input("Practice topic", key="practice_topic")

    if st.button("Generate practice question", use_container_width=True):
        if not subject.strip() or not topic.strip():
            st.error("Enter both subject and topic.")
        else:
            context, _ = document_context(f"{subject} {topic}")
            if not context:
                st.warning("Upload and index learning material before generating practice.")
            else:
                generation_model = model
                if model.lower().startswith("qwen2.5:0.5b"):
                    generation_model = "qwen2.5:1.5b"
                    st.caption(
                        "Using the more reliable 1.5B model for structured practice JSON."
                    )
                practice_system = (
                    "Create exactly three practice items from the supplied material. "
                    "Make item 1 a short foundational/concept question, item 2 an applied "
                    "understanding question, and item 3 a coding/problem-solving exercise "
                    "when the subject/topic supports coding or computation; otherwise make "
                    "it an applied scenario/problem. Include questions such as definitions "
                    "of variables, strings, data types, and their use only when relevant to "
                    "the supplied subject/topic. Return only valid JSON with keys questions "
                    "(array of exactly 3 strings) and reference_answers "
                    "(array of exactly 3 strings). Do not include markdown."
                )
                practice_prompt = (
                    f"Learning material:\n{context}\n\n"
                    f"Subject: {subject}\nTopic: {topic}"
                )
                if len(practice_prompt) > 6000:
                    practice_prompt = practice_prompt[:6000]
                raw = ollama_text(
                    generation_model,
                    practice_system,
                    practice_prompt,
                    160,
                    json_output=True,
                )
                try:
                    generated = extract_json(raw)
                    questions = [str(item).strip() for item in generated["questions"]]
                    references = [str(item).strip() for item in generated["reference_answers"]]
                    if len(questions) != 3 or len(references) != 3:
                        raise ValueError("Exactly three questions and answers are required.")
                    if any(not item for item in questions + references):
                        raise ValueError("Question and answer fields cannot be empty.")
                    st.session_state.practice_questions = questions
                    st.session_state.practice_references = references
                    st.session_state.practice_question = "\n\n".join(
                        f"{index}. {question}" for index, question in enumerate(questions, 1)
                    )
                    st.session_state.practice_reference = "\n\n".join(
                        f"{index}. {reference}"
                        for index, reference in enumerate(references, 1)
                    )
                    for answer_index in range(1, 4):
                        st.session_state[f"student_answer_{answer_index}"] = ""
                except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
                    if generation_model.lower().startswith("qwen2.5:0.5b"):
                        st.error(
                            "The fastest 0.5B model did not produce valid structured JSON. "
                            "Select qwen2.5:1.5b or qwen3:4b in the sidebar and retry."
                        )
                    else:
                        st.error(
                            f"{generation_model} did not produce valid practice JSON. "
                            f"Retry or select qwen3:4b. Details: {exc}"
                        )

    questions = st.session_state.practice_questions
    if questions:
        student_answers = []
        for index, question in enumerate(questions, 1):
            st.markdown(f"**Question {index}:** {question}")
            student_answers.append(
                st.text_area(
                    f"Answer {index}",
                    key=f"student_answer_{index}",
                    height=110,
                )
            )
        if st.button("Submit answer", use_container_width=True):
            if any(not answer.strip() for answer in student_answers):
                st.error("Answer all three practice items.")
            else:
                combined_questions = "\n".join(
                    f"{index}. {question}"
                    for index, question in enumerate(questions, 1)
                )
                combined_answers = "\n".join(
                    f"{index}. {answer}"
                    for index, answer in enumerate(student_answers, 1)
                )
                raw = ollama_text(
                    model,
                    "Evaluate the student's answers objectively. "
                    "Return only valid JSON with keys score (0 to 100), feedback, strengths, weaknesses.",
                    "Questions:\n"
                    f"{combined_questions}\n\nReference answers:\n"
                    f"{st.session_state.practice_reference}\n\n"
                    f"Student answers:\n{combined_answers}",
                    96,
                    json_output=True,
                )
                try:
                    evaluation = extract_json(raw)
                    score = max(0.0, min(100.0, float(evaluation["score"])))
                    feedback = str(evaluation["feedback"])
                    strengths = evaluation.get("strengths", "")
                    weaknesses = evaluation.get("weaknesses", "")
                    st.metric("Score", f"{score:.0f}/100")
                    st.success(feedback)
                    if strengths:
                        st.write("**Strengths:**", strengths)
                    if weaknesses:
                        st.write("**Areas to improve:**", weaknesses)
                    learning_db.save_attempt(
                        st.session_state.username,
                        subject,
                        topic,
                        combined_questions,
                        combined_answers,
                        score,
                        feedback,
                    )
                    st.session_state.practice_questions = []
                    st.session_state.practice_references = []
                    st.session_state.practice_question = ""
                    st.session_state.practice_reference = ""
                except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
                    st.error(f"Could not evaluate the answer reliably: {exc}")


def show_progress(model: str) -> None:
    st.subheader("Learning progress")
    attempts = learning_db.list_attempts(st.session_state.username)
    if not attempts:
        st.info("Submit practice answers to generate a progress report.")
        return

    frame = pd.DataFrame(attempts)
    average = float(frame["score"].mean())
    c1, c2 = st.columns(2)
    c1.metric("Average score", f"{average:.1f}/100")
    c2.metric("Practice attempts", len(frame))

    topic_scores = frame.groupby("topic")["score"].mean().sort_values()
    st.bar_chart(topic_scores)
    st.dataframe(
        frame[["subject", "topic", "score", "feedback", "created_at"]],
        use_container_width=True,
        hide_index=True,
    )

    weakest = topic_scores.index[0]
    strongest = topic_scores.index[-1]
    recent = frame.head(5).to_dict("records")
    context = "\n".join(
        f"{row['subject']} / {row['topic']}: {row['score']} — {row['feedback']}"
        for row in recent
    )
    if st.button("Generate recommendation", use_container_width=True):
        output = st.empty()
        ollama_stream_text(
            model,
            "Use recent learner performance to give one specific next lesson and one brief study plan.",
            f"Weakest topic: {weakest}\nStrongest topic: {strongest}\n"
            f"Recent performance:\n{context}",
            output,
        )


def main() -> None:
    setup_page()
    initialize_state()
    learning_db.initialize()
    if not st.session_state.authenticated:
        show_login()
        st.stop()

    model = show_settings()
    st.title("🎓 Personalized AI Tutor")
    profile_tab, learn_tab, practice_tab, progress_tab = st.tabs(
        ["Profile", "Learn", "Practice", "Progress"]
    )
    with profile_tab:
        show_profile()
    with learn_tab:
        show_learning(model)
    with practice_tab:
        show_practice(model)
    with progress_tab:
        show_progress(model)


if __name__ == "__main__":
    main()
