import os
import pandas as pd

templates = {
    'fd': ['bank_name', 'principal_inr', 'interest_rate', 'compounding', 'start_date', 'maturity_date', 'notes'],
    'loans': ['loan_type', 'lender', 'outstanding_principal_inr', 'interest_rate', 'emi_inr', 'remaining_tenure_months', 'next_due_date', 'notes'],
    'credit_cards': ['card_name', 'issuer', 'outstanding_inr', 'credit_limit_inr', 'payment_due_date'],
    'us_equities': ['ticker', 'quantity', 'avg_buy_price_usd', 'notes'],
    'coin_collection': ['coin_name', 'metal', 'mint_year', 'quantity', 'estimated_value_per_coin_inr', 'notes'],
    'ppf': ['current_balance_inr', 'source_institution', 'annual_interest_rate', 'last_updated_date'],
    'epf': ['current_balance_inr', 'employee_contribution_ytd', 'employer_contribution_ytd', 'last_updated_date'],
    'emergency_fund': ['institution_name', 'current_balance_inr', 'notes'],
    'bank_balance': ['bank_name', 'account_type', 'balance_inr', 'as_of_date'],
}

os.makedirs('templates', exist_ok=True)
for name, columns in templates.items():
    df = pd.DataFrame(columns=columns)
    df.to_excel(f'templates/{name}_template.xlsx', index=False)
    
print('Successfully generated 9 template files in backend/templates/')
