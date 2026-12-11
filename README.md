# Risk alert + n8n (all data SIMULATED)

1. `pip install -r requirements.txt`
2. `python make_customers.py`   -> data/customers.json (30 fictional customers)
3. `python train_model.py`      -> trains logistic regression, prints held-out metrics
4. `python run_inference.py`    -> data/risk_scores.json (risk %, tier, explanation)
5. Serve the file for n8n:  `cd data` then `python -m http.server 8000`
6. Run n8n (`npx n8n`), import `n8n_high_risk_alert.json`, open the
   "Email Account Manager" node, choose/create an SMTP credential (Gmail + App Password),
   set your TEST address in From/To, then click "Execute workflow".

Notes: if n8n runs in Docker use http://host.docker.internal:8000/risk_scores.json
in the "Get Risk Scores" node. If the HTTP node returns one item holding the whole array,
add a "Split Out" node before the filter.
