# Model Creation and Training Code (model.py)
from flask import Flask, request, render_template, jsonify
import pickle
import pandas as pd
import numpy as np
import os
from datetime import datetime
import math

model_path = "Loan_approval_model.pkl"
lr_path = "Loan_determine_model.pkl"

try:
    with open(model_path, 'rb') as f:
        model = pickle.load(f)
    with open(lr_path, 'rb') as g:
        lr = pickle.load(g)
    print("Models loaded successfully!")
except FileNotFoundError as e:
    print(f"Model file not found: {e}")
    print("Please run model.py first to generate the model files.")
    model = None
    lr = None

app = Flask(__name__)

@app.route("/")
def dashboard():
    return render_template("dashboard.html")

@app.route("/loan-application")
def loan_application():
    return render_template("index.html")

@app.route("/eligibility-check", methods=['POST'])
def check_eligibility():
    try:
        data = request.get_json() if request.is_json else request.form
        
        eligibility_data = calculate_eligibility(data)
        
        result = {
            'success': True,
            'eligibility': eligibility_data,
            'timestamp': datetime.now().isoformat()
        }
        
        if request.is_json:
            return jsonify(result)
        else:
            return render_template('eligibility_result.html', result=result)
            
    except Exception as e:
        error_result = {
            'success': False,
            'error': f'An error occurred during eligibility check: {str(e)}'
        }
        if request.is_json:
            return jsonify(error_result)
        else:
            return render_template('eligibility_result.html', result=error_result)

@app.route("/credit-score", methods=['POST'])
def get_credit_score():
    try:
        data = request.get_json() if request.is_json else request.form
        
        credit_data = calculate_credit_score(data)
        
        result = {
            'success': True,
            'credit_score': credit_data,
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Credit score calculation failed: {str(e)}'
        })

@app.route("/loan-calculator", methods=['POST'])
def loan_calculator():
    try:
        data = request.get_json() if request.is_json else request.form
        
        principal = float(data.get('loan_amount', 0))
        tenure = float(data.get('loan_period', 10))
        
        scenarios = []
        interest_rates = [7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 11.5, 12.0]
        
        for rate in interest_rates:
            emi = calculate_emi(principal, tenure, rate)
            total_payment = emi * tenure * 12
            total_interest = total_payment - principal
            
            scenarios.append({
                'interest_rate': rate,
                'emi': round(emi),
                'total_payment': round(total_payment),
                'total_interest': round(total_interest),
                'interest_percentage': round((total_interest / principal) * 100, 2)
            })
        
        result = {
            'success': True,
            'loan_amount': principal,
            'tenure_years': tenure,
            'scenarios': scenarios,
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Loan calculation failed: {str(e)}'
        })

@app.route("/eligibility")
def eligibility_page():
    return render_template("eligibility.html")

@app.route("/credit-score-page")
def credit_score_page():
    return render_template("credit_score.html")

@app.route("/loan-calculator-page")
def loan_calculator_page():
    return render_template("loan_calculator.html")
@app.route("/predict", methods=['POST'])
def loan_approval():
    try:
        if model is None or lr is None:
            return jsonify({
                'error': 'Models not loaded. Please run model.py first.',
                'success': False
            })
        
        data = request.get_json() if request.is_json else request.form
        
        gender = int(data['gender'])
        marital_status = int(data['marital_status'])
        education = int(data['education'])
        self_employed = int(data['self_employed'])
        applicant_income = float(data['applicant_income'])
        coapplicant_income = float(data['coapplicant_income'])
        total_income = applicant_income + coapplicant_income
        loan_amount = float(data['loan_amount'])
        loan_period = int(data['loan_period'])
        credit_history = int(data['credit_history'])
        
        features = np.array([[gender, marital_status, education, self_employed,
                              applicant_income, coapplicant_income, total_income,
                              loan_amount, loan_period, credit_history]])

        prediction = model.predict(features)[0]
        predicted_loan_amount = lr.predict([[total_income]])[0]

        if prediction == 0:
            result = {
                'success': True,
                'approved': True,
                'message': 'Congratulations! Your loan has been approved.',
                'recommended_amount': int(predicted_loan_amount),
                'total_income': int(total_income),
                'total_income_actual': int(total_income * 1000),
                'requested_amount': int(loan_amount)
            }
        else:
            result = {
                'success': True,
                'approved': False,
                'message': 'Sorry, your loan application has been rejected.',
                'total_income': int(total_income),
                'total_income_actual': int(total_income * 1000),
                'requested_amount': int(loan_amount),
                'reasons': get_rejection_reasons(features[0])
            }
        
        if request.is_json:
            return jsonify(result)
        else:
            return render_template('result.html', result=result)
            
    except Exception as e:
        error_result = {
            'success': False,
            'error': f'An error occurred: {str(e)}'
        }
        if request.is_json:
            return jsonify(error_result)
        else:
            return render_template('result.html', result=error_result)

def calculate_credit_score(data):
    base_score = 300
    
    total_income = float(data.get('applicant_income', 0)) + float(data.get('coapplicant_income', 0))
    if total_income >= 200:
        income_score = 200
    elif total_income >= 100:
        income_score = 160
    elif total_income >= 75:
        income_score = 120
    elif total_income >= 50:
        income_score = 80
    elif total_income >= 25:
        income_score = 40
    else:
        income_score = 20
    
    employment_score = 60 if int(data.get('self_employed', 1)) == 1 else 40
    
    education_score = 50 if int(data.get('education', 1)) == 0 else 20
    
    credit_history_score = 150 if int(data.get('credit_history', 1)) == 0 else 30
    
    age_score = 60
    
    marital_score = 25 if int(data.get('marital_status', 1)) == 0 else 15
    
    loan_amount = float(data.get('loan_amount', 0))
    monthly_emi = calculate_emi(loan_amount, float(data.get('loan_period', 10)), 8.5)
    debt_ratio = (monthly_emi / (total_income * 1000)) * 100 if total_income > 0 else 100
    
    if debt_ratio <= 20:
        debt_score = 50
    elif debt_ratio <= 30:
        debt_score = 40
    elif debt_ratio <= 40:
        debt_score = 25
    elif debt_ratio <= 50:
        debt_score = 15
    else:
        debt_score = 5
    
    total_score = base_score + income_score + employment_score + education_score + credit_history_score + age_score + marital_score + debt_score
    
    credit_score = min(850, max(300, total_score))
    
    return {
        'total_score': credit_score,
        'breakdown': {
            'income_score': income_score,
            'employment_score': employment_score,
            'education_score': education_score,
            'credit_history_score': credit_history_score,
            'age_score': age_score,
            'marital_score': marital_score,
            'debt_score': debt_score
        },
        'rating': get_credit_rating(credit_score),
        'debt_to_income_ratio': round(debt_ratio, 2)
    }

def get_credit_rating(score):
    if score >= 800:
        return {'grade': 'Excellent', 'description': 'Outstanding credit profile', 'color': '#2ecc71'}
    elif score >= 740:
        return {'grade': 'Very Good', 'description': 'Very reliable borrower', 'color': '#27ae60'}
    elif score >= 670:
        return {'grade': 'Good', 'description': 'Good credit standing', 'color': '#f39c12'}
    elif score >= 580:
        return {'grade': 'Fair', 'description': 'Below average credit', 'color': '#e67e22'}
    else:
        return {'grade': 'Poor', 'description': 'High risk borrower', 'color': '#e74c3c'}

def calculate_emi(principal, tenure_years, interest_rate):
    monthly_rate = interest_rate / (12 * 100)
    tenure_months = tenure_years * 12
    
    if monthly_rate == 0:
        return principal / tenure_months
    
    emi = (principal * monthly_rate * (1 + monthly_rate)**tenure_months) / ((1 + monthly_rate)**tenure_months - 1)
    return round(emi, 2)

def calculate_eligibility(data):
    total_income = float(data.get('applicant_income', 0)) + float(data.get('coapplicant_income', 0))
    total_income_monthly = total_income * 1000
    
    max_loan_by_income = total_income_monthly * 60
    
    max_affordable_emi = total_income_monthly * 0.4
    loan_period = float(data.get('loan_period', 10))
    
    interest_rates = [7.5, 8.5, 9.5, 10.5, 11.5]
    max_loans = []
    
    for rate in interest_rates:
        monthly_rate = rate / (12 * 100)
        tenure_months = loan_period * 12
        
        if monthly_rate == 0:
            max_loan = max_affordable_emi * tenure_months
        else:
            max_loan = (max_affordable_emi * ((1 + monthly_rate)**tenure_months - 1)) / (monthly_rate * (1 + monthly_rate)**tenure_months)
        
        max_loans.append({
            'interest_rate': rate,
            'max_loan_amount': round(max_loan),
            'emi': round(max_affordable_emi)
        })
    
    credit_data = calculate_credit_score(data)
    
    credit_multiplier = get_credit_multiplier(credit_data['total_score'])
    adjusted_max_loan = min(max_loan_by_income, max_loans[1]['max_loan_amount']) * credit_multiplier
    
    requested_amount = float(data.get('loan_amount', 0))
    requested_emi = calculate_emi(requested_amount, loan_period, 8.5)
    emi_to_income_ratio = (requested_emi / total_income_monthly) * 100
    
    return {
        'eligible': True,
        'max_eligible_amount': round(adjusted_max_loan),
        'recommended_amount': round(adjusted_max_loan * 0.8),
        'requested_amount': requested_amount,
        'requested_emi': requested_emi,
        'emi_to_income_ratio': round(emi_to_income_ratio, 2),
        'max_affordable_emi': round(max_affordable_emi),
        'loan_options': max_loans,
        'credit_score_data': credit_data,
        'eligibility_factors': {
            'income_adequacy': 'Good' if total_income >= 50 else 'Fair' if total_income >= 25 else 'Poor',
            'debt_burden': 'Low' if emi_to_income_ratio <= 30 else 'Medium' if emi_to_income_ratio <= 40 else 'High',
            'credit_profile': credit_data['rating']['grade'],
            'employment_stability': 'Stable' if int(data.get('self_employed', 1)) == 1 else 'Self-employed'
        }
    }

def get_credit_multiplier(credit_score):
    if credit_score >= 800:
        return 1.0
    elif credit_score >= 740:
        return 0.9
    elif credit_score >= 670:
        return 0.75
    elif credit_score >= 580:
        return 0.6
    else:
        return 0.4

def get_rejection_reasons(features):
    reasons = []
    
    gender, marital_status, education, self_employed, applicant_income, \
    coapplicant_income, total_income, loan_amount, loan_period, credit_history = features
    
    if credit_history == 1:
        reasons.append("Poor credit history")
    
    if total_income < 70:
        reasons.append("Low total income")
    
    if loan_amount > total_income * 5:
        reasons.append("Requested loan amount too high relative to income")
    
    if education == 1:
        reasons.append("Education level may affect loan approval")
    
    if not reasons:
        reasons.append("Application doesn't meet current lending criteria")
    
    return reasons

@app.route("/api/validate", methods=['POST'])
def validate_form():
    try:
        data = request.get_json()
        errors = {}
        
        if 'applicant_income' in data:
            income = float(data['applicant_income'])
            if income <= 0:
                errors['applicant_income'] = 'Income must be greater than 0'
            elif income > 1000:
                errors['applicant_income'] = 'Please enter income in thousands (e.g., 50 for ₹50,000/month)'
        
        if 'coapplicant_income' in data:
            co_income = float(data['coapplicant_income'])
            if co_income < 0:
                errors['coapplicant_income'] = 'Co-applicant income cannot be negative (enter 0 if no co-applicant)'
        
        if 'loan_amount' in data:
            loan_amt = float(data['loan_amount'])
            if loan_amt <= 0:
                errors['loan_amount'] = 'Loan amount must be greater than 0'
        
        if 'loan_period' in data:
            period = int(data['loan_period'])
            if period <= 0 or period > 30:
                errors['loan_period'] = 'Loan period must be between 1 and 30 years'
        
        return jsonify({
            'valid': len(errors) == 0,
            'errors': errors
        })
        
    except Exception as e:
        return jsonify({
            'valid': False,
            'errors': {'general': 'Validation error occurred'}
        })

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=5000)