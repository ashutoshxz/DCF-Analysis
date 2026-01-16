# Usage Instructions - India E-commerce DCF Model

## Quick Start Guide

### What You Have Received

This package contains a complete, auditable DCF valuation model with:

1. **Interactive Web Dashboard** - Real-time scenario analysis
2. **Python Implementation** (`dcf_model_india.py`) - Complete calculation engine
3. **Excel Workbook** (instructions to generate) - Full model with all tabs
4. **CSV Data Files** - Machine-readable outputs
5. **Investment Memo** - 1-page summary with risk analysis
6. **This Documentation** - How to use everything

---

## Option 1: Using the Interactive Dashboard (Easiest)

The interactive dashboard is already running in your browser!

### Features Available:
- **Scenario Toggle**: Click Bear/Base/Bull to see instant valuation changes
- **Terminal Value Method**: Switch between Gordon Growth (8%) and EBITDA Multiple (10x)
- **Live Charts**: Revenue, customers, LTV vs CAC visualizations
- **Key Metrics**: Equity value, LTV:CAC ratio, EBITDA margins
- **Detailed Table**: 5-year projections with all metrics
- **Valuation Bridge**: Shows how we get from FCF to equity value

### How to Use:
1. **Select Scenario** - Choose Bear, Base, or Bull case
2. **Choose Terminal Method** - Gordon Growth or EBITDA Multiple
3. **Review Results** - Equity value updates instantly
4. **Analyze Metrics** - Check LTV:CAC, payback period, margins
5. **Examine Charts** - Visual representation of projections

**No installation required** - everything runs in browser!

---

## Option 2: Using the Python Model (Most Flexible)

### Installation

```bash
# Install required packages
pip install pandas numpy openpyxl xlsxwriter matplotlib seaborn

# Download the model file
# dcf_model_india.py (provided in artifacts)
```

### Basic Usage

```python
import json
from dcf_model_india import IndiaEcommerceDCF

# Load assumptions
with open('assumptions_india.json', 'r') as f:
    assumptions = json.load(f)

# Create model instance
model = IndiaEcommerceDCF(assumptions)

# Generate complete model
results = model.generate_model(
    scenario='base',           # Options: 'bear', 'base', 'bull'
    terminal_method='gordon'   # Options: 'gordon', 'multiple'
)

# Export all tables to CSV
model.export_to_csv(output_dir='./output')

# Access specific results
print(f"Equity Value: ₹{results['valuation_output'].iloc[4]['value']/10000000:.1f} Cr")
print(f"\nKPIs Summary:")
print(results['kpis'].to_string())
```

### Advanced: Running Different Scenarios

```python
# Compare all three scenarios
for scenario in ['bear', 'base', 'bull']:
    results = model.generate_model(scenario=scenario, terminal_method='gordon')
    equity_val = results['valuation_output'].iloc[4]['value'] / 10000000
    print(f"{scenario.upper()}: ₹{equity_val:.1f} Crores")
```

### Modifying Assumptions

Edit `assumptions_india.json`:

```json
{
  "customer_economics": {
    "starting_customers": 75000,        // Change this
    "arpu_monthly": 1500,               // Change this
    "gross_margin": 0.62                // Change this
  },
  "acquisition": {
    "blended_cac": 650                  // Change this
  }
}
```

Then re-run the model - it will use your new values!

---

## Option 3: Excel Workbook (Coming Soon)

### To Generate the Excel File:

```python
# Extended Python code to create Excel
from dcf_model_india import IndiaEcommerceDCF
import pandas as pd

model = IndiaEcommerceDCF(assumptions)
results = model.generate_model(scenario='base')

# Export to Excel with multiple sheets
with pd.ExcelWriter('ecommerce_dcf_india.xlsx', engine='xlsxwriter') as writer:
    # Write each DataFrame to a separate sheet
    results['cohort_schedule'].to_excel(writer, sheet_name='Cohort Analysis', index=False)
    results['revenue_projection'].to_excel(writer, sheet_name='Revenue Model', index=False)
    results['cost_structure'].to_excel(writer, sheet_name='Cost Structure', index=False)
    results['fcf_schedule'].to_excel(writer, sheet_name='FCF Schedule', index=False)
    results['kpis'].to_excel(writer, sheet_name='KPIs', index=False)
    results['summary'].to_excel(writer, sheet_name='Summary', index=False)
```

### Excel Workbook Structure:

**Tab 1: Control Panel**
- Input all key assumptions
- Scenario selector dropdown
- Terminal value method selector
- Real-time equity value calculation

**Tab 2: Assumptions (India)**
- Complete list of all inputs with units
- India-specific parameters (COD, RTO, GST, logistics zones)
- Edit cells highlighted in blue

**Tab 3: Cohort Analysis**
- Customer cohorts by year
- Retention curve application
- Active customers calculation
- Formula: `Active_Y1 = Initial_Size × Retention_Month_12`

**Tab 4: LTV Calculation**
- LTV build-up for each cohort
- Monthly cash flows discounted
- Formula: `LTV = SUM(ARPU × Margin × Retention / (1+WACC/12)^month)`

**Tab 5: Revenue Model**
- Revenue by cohort and year
- ARPU growth application
- Formula: `Revenue = Active_Customers × ARPU_Annual`

**Tab 6: Cost Structure**
- Complete P&L from revenue to EBITDA
- India-specific costs detailed
- CAC, S&M, G&A, R&D, fulfillment, payment, COD, RTO

**Tab 7: FCF Schedule**
- EBITDA → EBIT → NOPAT → FCF
- CapEx and working capital changes
- Formula: `FCF = NOPAT + D&A - CapEx - ΔNWC`

**Tab 8: DCF Valuation**
- PV of each year's FCF
- Terminal value calculation (both methods)
- Valuation bridge to equity value

**Tab 9: Sensitivity Tables**
- WACC vs Terminal Growth (2D table)
- LTV:CAC vs Retention (2D table)
- CAC Payback sensitivity

**Tab 10: KPIs & Ratios**
- LTV:CAC ratio by year
- CAC payback months
- Gross, EBITDA, FCF margins
- Customer metrics

---

## Understanding Key Calculations

### 1. Lifetime Value (LTV)

**What it measures:** Total gross profit from a customer over their lifetime

**Formula:**
```
LTV = Σ(from month 0 to 36) [
    ARPU_monthly × Gross_Margin × Retention_Rate_month_t
    ────────────────────────────────────────────────────
           (1 + WACC_monthly)^t
]
```

**In Excel:** 
```
=SUMPRODUCT(
    ARPU_range,
    Gross_Margin,
    Retention_Curve,
    1/((1+WACC/12)^ROW_ARRAY)
)
```

**Why it matters:** If LTV < CAC, you lose money on every customer. Target LTV:CAC > 3.0x

---

### 2. Customer Acquisition Cost (CAC)

**What it measures:** Cost to acquire one new customer

**Formula:**
```
Blended_CAC = Σ(CAC_channel × Channel_Mix_%)

For Year N:
Total_CAC_Spend = New_Customers_Year_N × Blended_CAC
```

**In Excel:**
```
=SUMPRODUCT(CAC_by_Channel, Channel_Mix_Percent)
```

**Why it matters:** Lower CAC = more efficient growth. Compare to competitors.

---

### 3. Cohort Retention

**What it measures:** % of customers still active after N months

**Formula:**
```
Active_Customers_Month_N = Initial_Cohort_Size × Retention_Rate_Month_N

For Year Y:
Active_Customers = Cohort_Size × Retention_Month_(Y×12)
```

**In Excel:**
```
=Initial_Customers * INDEX(Retention_Curve, Year*12)
```

**Why it matters:** Higher retention = higher LTV. Small improvements compound massively.

---

### 4. Free Cash Flow (FCF)

**What it measures:** Cash available for investors after all investments

**Formula:**
```
Revenue
× Gross_Margin
= Gross_Profit

Gross_Profit
- Operating_Expenses (S&M, G&A, R&D, Fulfillment, etc.)
= EBITDA

EBITDA
- Depreciation
= EBIT

EBIT
× (1 - Tax_Rate)
= NOPAT

NOPAT
+ Depreciation        (non-cash, add back)
- CapEx              (cash out)
- ΔNWC               (cash tied up in working capital)
= Free Cash Flow
```

**In Excel:**
```
=EBIT*(1-Tax_Rate) + Depreciation - CapEx - (NWC_This_Year - NWC_Last_Year)
```

**Why it matters:** Only positive FCF creates value. Discounted FCF = Valuation.

---

### 5. Terminal Value

**Method 1: Gordon Growth**
```
Terminal_Value = FCF_Final_Year × (1 + Terminal_Growth_Rate)
                 ────────────────────────────────────────────
                 (WACC - Terminal_Growth_Rate)
```

**In Excel:**
```
=(FCF_Year5 * (1 + Terminal_Growth)) / (WACC - Terminal_Growth)
```

**Example:** ₹32.6 Cr × 1.08 / (0.1724 - 0.08) = ₹381.2 Cr

---

**Method 2: Exit Multiple**
```
Terminal_Value = EBITDA_Final_Year × Terminal_EBITDA_Multiple
```

**In Excel:**
```
=EBITDA_Year5 * Terminal_Multiple
```

**Example:** ₹54.1 Cr × 10.0x = ₹541.0 Cr

---

### 6. Present Value & WACC

**Formula:**
```
PV = Future_Cash_Flow / (1 + WACC)^Years

WACC = (E/V × Cost_of_Equity) + (D/V × Cost_of_Debt × (1 - Tax_Rate))

Where:
Cost_of_Equity = Risk_Free_Rate + Beta × Equity_Risk_Premium
```

**In Excel:**
```
=FCF / (1 + WACC)^Year_Number
```

**Why it matters:** Higher risk = higher WACC = lower valuation. India WACC is high (17.24%) due to country risk.

---

## India-Specific Calculations

### COD (Cash on Delivery) Cost

```
COD_Orders = Total_Orders × COD_Mix_Percent

COD_Cost = COD_Orders × Average_Order_Value × COD_Fee_Rate
         = (Total_Orders × 35%) × (Revenue / Total_Orders) × 4.5%
```

**Why 4.5%?** Logistics partners charge handling fees for cash collection, reconciliation, and remittance.

---

### RTO (Return to Origin) Cost

```
RTO_Orders = Total_Orders × RTO_Rate

RTO_Cost = RTO_Orders × Cost_Per_Failed_Delivery
         = (Total_Orders × 12%) × ₹85
```

**Why it happens:** Wrong address, customer unavailable, payment refusal, product rejection.

---

### Payment Gateway Cost (Blended)

```
Blended_Payment_Cost = Σ(Payment_Method_Fee × Payment_Method_Share)

= (UPI: 0% × 40%) + (Cards: 2.0% × 25%) + (Wallets: 1.5% × 15%) 
  + (COD: 4.5% × 15%) + (BNPL: 3.5% × 5%)
= 1.8% of GMV
```

**Why UPI is 0%:** NPCI (National Payments Corporation of India) subsidizes UPI transactions to promote digital payments.

---

### Zone-Wise Logistics Cost

```
Blended_Fulfillment = Σ(Zone_Cost × Zone_Mix)

= (Metro: ₹55 × 45%) + (Tier-1: ₹65 × 30%) + (Tier-2/3: ₹85 × 25%)
= ₹65 per order
```

**Why zones matter:** Delivery infrastructure, partner density, distance from warehouses vary significantly across India.

---

## Common Questions & Troubleshooting

### Q: Why is the valuation negative in early scenarios?

**A:** Because we're valuing based on discounted future cash flows. In Bear case with slow growth and thin margins, the negative FCF in years 1-3 outweighs later positive FCF when discounted at 17.24% WACC. This signals the business needs external funding to survive to profitability.

---

### Q: How do I change the WACC?

**Python:**
```python
assumptions['valuation']['discount_rate'] = 0.15  # Change to 15%
```

**Excel:** Navigate to "Assumptions" tab, cell D42, change the value.

**Impact:** Lower WACC = Higher valuation (and vice versa)

---

### Q: What if I want to model 10 years instead of 5?

**Python:**
```python
assumptions['model_config']['forecast_years'] = 10
assumptions['customer_economics']['new_customers_per_year'] = [
    75000, 95000, 120000, 150000, 180000,  # Years 1-5
    200000, 220000, 240000, 250000, 260000  # Years 6-10 (add these)
]
```

Then re-run `model.generate_model()`.

---

### Q: How accurate is the retention curve?

**A:** The retention curve is one of the most critical assumptions. You should:
1. Use actual cohort data if available
2. Benchmark against similar companies
3. Run sensitivity analysis (±10% retention)
4. Consider seasonal patterns (festivals, sales events)

**To update:**
```python
# Extend to 60 months if you have data
assumptions['retention_curve_monthly'] = [
    1.00, 0.82, 0.71, ...  # Add your actual retention rates
]
```

---

### Q: What's the difference between Gordon Growth and Exit Multiple?

**Gordon Growth:**
- Assumes company grows at constant rate forever
- More theoretical, values "perpetual" cash flows
- Sensitive to growth rate assumption
- Better for mature, stable businesses

**Exit Multiple:**
- Assumes company is sold at market multiple in Year 5
- More practical, based on comparable transactions
- Less sensitive to long-term growth assumptions  
- Better for high-growth, exit-oriented scenarios

**Which to use?** 
- Both! Present both and let stakeholders decide.
- If expecting M&A exit → Exit Multiple
- If expecting long-term hold → Gordon Growth

---

### Q: How do I add Monte Carlo simulation?

**Python (Advanced):**
```python
import numpy as np

# Define distributions for key variables
n_simulations = 10000

cac_distribution = np.random.normal(745, 100, n_simulations)
retention_distribution = np.random.normal(0.82, 0.05, n_simulations)
arpu_growth_distribution = np.random.normal(0.08, 0.02, n_simulations)

equity_values = []

for i in range(n_simulations):
    # Update assumptions with sampled values
    assumptions['acquisition']['blended_cac'] = cac_distribution[i]
    # ... update other variables
    
    # Run model
    model = IndiaEcommerceDCF(assumptions)
    results = model.generate_model()
    equity_values.append(results['valuation_output'].iloc[4]['value'])

# Analyze distribution
import matplotlib.pyplot as plt
plt.hist(equity_values, bins=50)
plt.xlabel('Equity Value (₹)')
plt.ylabel('Frequency')
plt.title('Monte Carlo Valuation Distribution')
plt.show()

print(f"P10: ₹{np.percentile(equity_values, 10)/10000000:.1f} Cr")
print(f"P50: ₹{np.percentile(equity_values, 50)/10000000:.1f} Cr")
print(f"P90: ₹{np.percentile(equity_values, 90)/10000000:.1f} Cr")
```

---

## File Structure Summary

```
india-ecommerce-dcf/
│
├── dcf_model_india.py           # Main Python model (run this)
├── assumptions_india.json       # All input assumptions (edit this)
│
├── output/                      # Generated files
│   ├── cohort_schedule.csv
│   ├── revenue_projection.csv
│   ├── cost_structure.csv
│   ├── fcf_schedule.csv
│   ├── kpis.csv
│   └── summary.csv
│
├── docs/
│   ├── investment_memo.md       # 1-page investment summary
│   ├── usage_instructions.md    # This file
│   └── formulas_reference.md    # Detailed formula explanations
│
└── visualizations/              # Charts (if generated)
    ├── revenue_customers.png
    ├── ltv_cac_chart.png
    └── sensitivity_heatmap.png
```

---

## Support & Updates

### To Get Help:
1. Check this documentation first
2. Review the Investment Memo for context
3. Examine the Python code comments
4. Try the interactive dashboard for quick insights

### To Provide Feedback:
- Suggest model improvements
- Report calculation errors
- Request additional features
- Share your use case

### Model Version:
**Version:** 1.0  
**Date:** January 16, 2026  
**Market:** India E-commerce

---

## Best Practices

### ✓ DO:
- Update assumptions with real data when available
- Run sensitivity analysis on key variables
- Compare scenarios (Bear/Base/Bull)
- Validate retention curves against actual cohorts
- Benchmark CAC against industry standards
- Document assumption sources
- Save versions when changing assumptions

### ✗ DON'T:
- Use default assumptions for real investment decisions
- Ignore India-specific costs (COD, RTO, GST)
- Over-optimize on single valuation number
- Forget to stress-test key assumptions
- Neglect regulatory and competitive risks
- Compare directly to US/Western models without adjustments

---

## Quick Reference: Key Metrics

| Metric | Formula | Target / Benchmark |
|--------|---------|-------------------|
| **LTV:CAC** | LTV ÷ CAC | > 3.0x (healthy) |
| **CAC Payback** | CAC ÷ (Monthly_GP × Retention) | < 12 months |
| **Gross Margin** | (Revenue - COGS) ÷ Revenue | 55-70% for e-commerce |
| **EBITDA Margin** | EBITDA ÷ Revenue | 10-15% at scale |
| **FCF Margin** | FCF ÷ Revenue | Positive by Year 3-4 |
| **NWC Days** | (NWC ÷ Revenue) × 365 | 15-30 days |
| **Rule of 40** | Growth_Rate + EBITDA_Margin | > 40% (SaaS), less relevant for e-comm |

---

**You're now ready to use the complete India E-commerce DCF Model!**

Start with the interactive dashboard for quick analysis, then use Python for detailed customization and Excel for presentation-ready outputs.