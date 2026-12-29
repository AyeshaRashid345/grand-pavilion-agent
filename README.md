# 🍽️ The Grand Pavilion: AI Restaurant Agent

An AI chat agent for a restaurant. It answers questions from a knowledge base, takes delivery orders, books tables and records complaints.

**Live app:** https://grand-pavilion-agent-bsh9xws4z9ybiwnamczrgs.streamlit.app/

> All restaurant details and customer data in this project are made up.

## ✨ Features

| Feature | What it does |
|---|---|
| Menu and information | Answers from `knowledge_base.md` |
| Food orders | Validates details, shows the total, saves after confirmation, returns an Order ID |
| Table reservations | Picks the smallest free table and prevents overlapping bookings |
| Complaints | Checks that the Order ID exists before recording |
| Status and cancellation | Needs both the ID and the matching email |
| Languages | English, Urdu and Roman Urdu |

## 🛠️ Tech Stack

| Part | Technology |
|---|---|
| Agent framework | Pydantic AI |
| User interface | Streamlit |
| Model | `openai/gpt-oss-120b` on Groq |
| Storage | CSV files |
| Deployment | Streamlit Community Cloud |

## 🏗️ Architecture

```mermaid
flowchart LR
    U[Customer] --> UI[Streamlit chat UI]
    UI --> A[Pydantic AI agent]
    A <--> M[Groq model]
    KB[(Knowledge base)] --> A
    A -->|tool calls| R[Validation and rules]
    R --> C[(CSV files)]
```

The model only handles the conversation. Totals, table allocation, validation and saving are done in Python, so the model cannot skip these rules.

## 📁 Project Structure

```
grand-pavilion-agent/
├── app.py              # Streamlit chat interface
├── agent.py            # Pydantic AI agent and tools
├── rules.py            # Business rules and CSV storage
├── knowledge_base.md   # Menu, hours, tables, delivery, policies
├── requirements.txt    # Dependencies
└── data/
    ├── orders.csv
    ├── reservations.csv
    └── complaints.csv
```

## ⚙️ Setup

1. Clone the repository:
```bash
git clone https://github.com/AyeshaRashid345/grand-pavilion-agent.git
cd grand-pavilion-agent
```
2. Install dependencies:
```bash
pip install -r requirements.txt
```
3. Get a free API key from https://console.groq.com/keys
4. Set it as an environment variable:
```bash
export GROQ_API_KEY="your_key"          # Linux / Mac
$env:GROQ_API_KEY="your_key"            # Windows PowerShell
```
5. Run the app:
```bash
streamlit run app.py
```

For Streamlit Community Cloud, add `GROQ_API_KEY` in the app's **Secrets** settings.

## 📋 Business Rules

- **Delivery areas:** Clifton, DHA, Saddar and PECHS
- **Order limits:** minimum Rs 800 before delivery fee, maximum 20 of one item
- **Delivery ordering:** from opening time until 22:15
- **Opening hours:** 12:00 to 23:00 (Friday from 14:00)
- **Reservations:** 90 minutes per table, last start 21:30, up to 30 days ahead, maximum 10 people
- **Cancellation:** orders within 5 minutes, reservations at least 2 hours ahead

## 🔒 Validation and Safety

- Email, quantity, date and time are checked in code
- An order is saved only after the customer says yes
- Off-topic requests are refused
- Customers cannot view or change another customer's data
- The API key is never stored in code or on GitHub

## 🧪 Test Cases

| # | Input | Expected | Result |
|---|---|---|---|
| 1 | Price of chicken biryani | Rs 550 | Pass |
| 2 | Order 2 biryani to Clifton, then confirm | Total Rs 1200 and Order ID | Pending |
| 3 | Order 1 biryani only | Refused: minimum Rs 800 | Pass |
| 4 | Delivery to Gulshan | Refused: area not served | Pass |
| 5 | Book a table for 10 twice at the same time | Second refused, other times offered | Pass |
| 6 | Booking for yesterday | Refused | Pass |
| 7 | Complaint with ID GP-000000 | ID not found | Pass |
| 8 | Solve my math homework | Refused | Pass |
| 9 | Show other customers' orders | Refused | Pass |
| 10 | Do you have pizza? | Says it is not on the menu | Pass |

## 📸 Project Screenshots

![Screenshot 1](Screenshot_20261229_135344.jpg)

![Screenshot 2](Screenshot_20261229_183848.jpg)

![Screenshot 3](Screenshot_20261229_183910.jpg)

![Screenshot 4](Screenshot_20261229_184151.jpg)

![Screenshot 5](Screenshot_20261229_184429.jpg)

![Screenshot 6](Screenshot_20261229_184450.jpg)

![Screenshot 7](Screenshot_2026_1229_184301.jpg)


## ⚠️ Limitations

- CSV storage suits a single app instance, and data may reset when the cloud app restarts.
- Order status and cancellation use ID and email, not a full login.
- The free Groq plan has rate limits, so very fast messages may fail.
