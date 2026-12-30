# High-Level Design: Personalized AI Tutor

## 1. Scope

The application implements personalized, document-grounded learning with:

- login;
- learner profile;
- ZIP upload containing PDF, DOCX, and Excel files;
- subject and topic selection;
- concept explanations;
- practice question generation;
- student answer submission;
- AI answer evaluation;
- hints and explanations;
- learning performance tracking;
- strengths/weakness identification;
- next-topic recommendation.

## 2. Business objectives

- personalize learning;
- improve conceptual understanding;
- provide instant feedback;
- identify strengths and weaknesses;
- recommend the next learning topic.

## 3. Architecture

```mermaid
flowchart LR
    Student --> Web[Streamlit Web Application]
    Web --> Profile[Learner Profile]
    Web --> Learning[Learn / Practice / Progress]
    Web --> RAG[Document RAG]
    RAG --> Chroma[(ChromaDB)]
    RAG --> OllamaEmbed[Ollama Embeddings]
    Learning --> OllamaChat[Ollama Chat Model]
    Profile --> SQLite[(learning.db)]
    Learning --> SQLite
    OllamaChat --> Feedback[Feedback / Evaluation / Recommendation]
```

## 4. Functional mapping

| ID | Requirement | Implementation |
|---|---|---|
| FR-01 | Enter basic profile | Profile tab stores name, age, grade, and goal |
| FR-02 | Select subject/topic | Subject/topic fields in Learn and Practice |
| FR-03 | Explain concepts | Learn tab uses indexed material and Ollama |
| FR-04 | Generate practice questions | Practice tab generates a question using retrieved material |
| FR-05 | Submit answers | Practice answer text area and submit action |
| FR-06 | Evaluate answers | Ollama evaluation produces score and feedback |
| FR-07 | Hints/explanations | Hint action and concept explanation |
| FR-08 | Track performance | SQLite attempts and Progress metrics/table |
| FR-09 | Identify strengths/weaknesses | Evaluation fields and topic score analysis |
| FR-10 | Recommend next lesson | Progress recommendation using weakest/strongest topics |

## 5. Logical components

- `main.py`: Streamlit UI, authentication, learning workflows, RAG prompts.
- `rag.py`: document extraction, chunking, Ollama embeddings, ChromaDB retrieval.
- `learning_db.py`: SQLite learner profile and attempt persistence.
- `learning.db`: local application data.
- Ollama: embedding and chat generation.
- ChromaDB: persistent indexed-document vector store.

## 6. Main workflow

1. Student signs in.
2. Student saves profile.
3. Student selects subject/topic.
4. Learning material is uploaded and indexed.
5. Tutor explains the concept.
6. Student requests practice.
7. AI generates a question.
8. Student submits an answer.
9. AI evaluates and records the attempt.
10. Progress identifies stronger/weaker topics.
11. AI recommends the next lesson.

## 7. Data model

```mermaid
erDiagram
    LEARNERS ||--o{ ATTEMPTS : makes
    LEARNERS {
        text username PK
        text name
        integer age
        text grade
        text goal
        text updated_at
    }
    ATTEMPTS {
        integer id PK
        text username FK
        text subject
        text topic
        text question
        text student_answer
        real score
        text feedback
        text created_at
    }
```

## 8. RAG and AI

Supported learning material formats are DOCX, PDF, XLSX, and XLS. Text is extracted, chunked, embedded with `nomic-embed-text`, and stored in ChromaDB. Retrieval supplies document context to:

ZIP archives are processed in memory. Supported PDF, DOCX, XLSX, and XLS members are indexed individually; unsupported members are reported and skipped. Member size and total archive limits protect local indexing resources.

- explanations;
- hints;
- practice generation;
- source-grounded tutor responses.

Answer evaluation compares the submitted answer with a model-produced reference answer and is stored as a 0–100 score.

## 9. Non-functional considerations

- Desktop/mobile browser usability is provided by responsive Streamlit components.
- AI response latency depends on local Ollama and hardware.
- Reliable evaluation is not guaranteed; evaluation should be treated as assistive and reviewed for high-stakes use.
- Profile and attempts are stored locally; production use requires encrypted managed storage.
- Demo credentials are not production authentication.
- Document uploads and model calls should have size/time limits in production.

## 10. Success criteria

- student can save a profile;
- student can select a subject/topic;
- tutor explains a topic;
- practice question is generated;
- answer can be submitted;
- answer receives score and feedback;
- attempts appear in progress;
- weakest/strongest topic analysis and next-topic recommendation are available.

## 11. Production gaps

- replace demo login with OIDC/SSO;
- secure PII and managed database;
- OCR for scanned PDFs;
- robust structured model-output validation;
- background document indexing;
- formal evaluation testing;
- audit and observability.
