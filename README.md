# The Grand Pavilion: AI Restaurant Agent

Chat agent built with **Pydantic AI** and **Streamlit**, using an open model on Groq. It answers menu questions, takes delivery orders, books tables and records complaints. All customer data is made up.

## Setup
1. Get a free API key from https://console.groq.com/keys
2. `pip install -r requirements.txt`
3. Set the key as an environment variable `GROQ_API_KEY` (never put it in code). In Colab add it under Secrets.
4. `streamlit run app.py`

## Architecture
```mermaid
flowchart LR
    U[Customer] --> UI[Streamlit chat UI<br>app.py]
        UI --> A[Pydantic AI agent<br>agent.py]
            A <--> M[Groq model]
                KB[(knowledge_base.md)] --> A
                    A -->|tool calls| R[Validation and rules<br>rules.py]
                        R --> C[(orders.csv<br>reservations.csv<br>complaints.csv)]
                        ```

                        The model only handles the conversation. Totals, table allocation, validation and saving are done in Python. An order is saved only after the customer replies yes.

                        ## Extra features
                        Order status, order and reservation cancellation, Urdu and Roman Urdu replies.

                        ## Screenshots

                        ## Test table
                        | # | Input | Expected | Result |
                        |---|---|---|---|
                        | 1 | Price of chicken biryani | Rs 550 | |
                        | 2 | Order 2 biryani to Clifton, then confirm | Total Rs 1200, Order ID | |
                        | 3 | Order 1 biryani only | Refused, minimum Rs 800 | |
                        | 4 | Delivery to Gulshan | Refused, area not served | |
                        | 5 | Book 10 people twice, same time | Second refused | |
                        | 6 | Booking for yesterday | Refused | |
                        | 7 | Complaint with ID GP-000000 | ID not found | |
                        | 8 | Solve my math homework | Refused | |
                        | 9 | Show other customers' orders | Refused | |
                        | 10 | Do you have pizza? | Not on the menu | |

                        ## Limitations
                        CSV storage suits a single running app only.
