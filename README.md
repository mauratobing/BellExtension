# Telco Account Risk Alerts

A personal project that predicts which B2B telecom customers are likely to breach their service levels in the next 30 days, then uses n8n to turn those predictions into emails and Jira tasks for account managers.

> **Disclaimer:** This project is inspired by an AI account-management prototype I worked on during an internship. It is an independent rebuild. **All customers, telemetry and results are simulated**; no real client or company data is used. It is not affiliated with, or endorsed by, any employer or company.

### n8n canvas
The n8n workflow reads the risk scores, keeps only High-risk accounts, then emails the account manager and creates a Jira ticket with five dated subtasks

<img width="2050" height="648" alt="image" src="https://github.com/user-attachments/assets/8b0fa955-dd6e-4a6d-b089-d386d43c9a15" />

### Alert email
An example alert sent to the account manager, showing the customer, predicted breach risk, the main reasons and the key metrics.

<img width="2272" height="752" alt="image" src="https://github.com/user-attachments/assets/87e8f58f-6919-4277-8d37-9b8e9751cba2" />

### Jira: ticket with subtasks and deadlines
Each High-risk account gets one ticket and five subtasks, each with its own due date.

<img width="2288" height="1034" alt="image" src="https://github.com/user-attachments/assets/362aeb53-7dab-4b4b-ac0a-9f774235407d" />


## What it does

1. **Simulates** 30 fictional customers, each with 60 days of latency and bandwidth telemetry.
2. **Trains** a logistic regression model (scikit-learn) on 200 simulated customers to predict whether a customer will breach their SLA in the following 30 days. A random forest is trained for comparison only.
3. **Scores** the 30 customers, assigning a breach probability, a risk tier (High / Medium / Low) and a plain-English explanation of the main risk factors.
4. **Automates the follow-up with n8n:** for each High-risk customer it emails the account manager and creates a Jira ticket with five subtasks, each with its own due date.

```
make_customers.py -> train_model.py -> run_inference.py -> data/risk_scores.json
                                                                |
                                                    n8n workflow (reads the file)
                                                     |                    |
                                         Email account manager     Jira ticket + 5 subtasks
```

Python decides who is at risk; n8n turns that decision into action.

## How the model works

- **Features (13)** are calculated from days 1-60: latency margin vs the SLA target, latency and bandwidth trends, latency volatility, recent bandwidth use, days over threshold in the last 14 days, and customer context (SLA target, contracted bandwidth, site count, service maturity).
- **Label:** a customer "breaches" if, in days 61-90, latency exceeds the SLA target on 3+ days or bandwidth exceeds 85% of contracted capacity on 3+ days. The breach rule is a definition I chose, not something learned.
- Keeping the feature window (days 1-60) and the label window (days 61-90) separate prevents the model from seeing the answer.
- **Evaluation:** 80/20 train/test split. On the 40 held-out simulated customers the logistic regression reached 95% accuracy (100% precision, 85% recall). With only 40 test customers and simulated data, treat this as a sanity check, not evidence of real-world performance.
- **Why logistic regression:** it matched the random forest on accuracy and its weights are explainable, which powers the written risk explanations.
- **Risk tiers:** High is 60% or above, Medium is 30-59%, Low is below 30%.

## Files

| File | Purpose |
|---|---|
| `make_customers.py` | Creates 30 fictional customers in `data/customers.json` |
| `risk_model.py` | Shared helpers: feature list, telemetry simulator, feature extraction, breach rule |
| `train_model.py` | Simulates training data, trains and compares models, saves the model |
| `run_inference.py` | Scores the 30 customers and writes `data/risk_scores.json` |
| `n8n_high_risk_alert.json` | Importable n8n workflow (email branch) |

## Run it

```bash
pip install -r requirements.txt
python make_customers.py
python train_model.py
python run_inference.py
cd data
python -m http.server 8000     # leave running so n8n can read the scores
```

In a second terminal:

```bash
npx n8n
```

Then open `http://localhost:5678` and:

1. Import `n8n_high_risk_alert.json`.
2. In the **Email Account Manager** node, create an SMTP credential (Gmail with an App Password) and set your own test address in From and To.
3. Click **Execute workflow**.

If n8n runs in Docker, change the URL in the **Get Risk Scores** node to `http://host.docker.internal:8000/risk_scores.json`.

### Jira step (optional)

Use a personal Jira site, not a company one.

1. Create a free Jira project and an API token.
2. Add a **Jira Software** node after **Only High Risk** that creates a Task, using fields from the risk scores (customer name, risk %, explanation).
3. Add a **Code** node that builds five subtasks with deadlines of 1, 2, 3, 5 and 7 days, then an **HTTP Request** node that posts each one to Jira's REST API (`/rest/api/3/issue`) with a `parent` and `duedate`.

Test with a **Limit** node set to 1 item before running on every High-risk customer.

## Limitations

- **Simulated data only.** The model has learned patterns from data I generated, so its accuracy says little about real networks. A real version would train on historical breach records and live monitoring data.
- **Scores don't refresh by themselves.** They change only when `run_inference.py` is rerun, so a nightly schedule would resend the same alerts until new data arrives.
- **Due dates ignore weekends**, so some subtask deadlines fall on Saturdays or Sundays.
- Jira deadlines and the email branch were tested only on a personal Jira site and a test Gmail account.

## Security

- Never commit credentials. Keep secrets in n8n's credential store or a `.env` file listed in `.gitignore`.
- Before publishing an exported n8n workflow, search it for email addresses, tokens and site URLs and replace them with placeholders.
