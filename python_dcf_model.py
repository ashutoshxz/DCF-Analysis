"""
India E-commerce DCF Valuation Model
Complete cohort-based DCF with India market dynamics
Author: Financial Model Generator
Date: 2026-01-16
"""

import pandas as pd
import numpy as np
import json
from datetime import datetime
from typing import Dict, List, Tuple
import warnings
warnings.filterwarnings('ignore')

class IndiaEcommerceDCF:
    """
    Discounted Cash Flow model for Indian e-commerce with:
    - Cohort-based customer modeling
    - India-specific costs (COD, RTO, GST, zone-wise logistics)
    - LTV:CAC calculations with payback analysis
    - Multiple terminal value methods
    - Sensitivity analysis
    """
    
    def __init__(self, assumptions: Dict):
        """Initialize model with assumptions dictionary"""
        self.assumptions = assumptions
        self.results = {}
        
    def calculate_retention_curve(self, months: int = 36) -> np.ndarray:
        """
        Generate retention curve for cohort analysis
        Returns: Array of retention rates from month 0 to month N
        """
        base_curve = self.assumptions['retention_curve_monthly']
        # Extend if needed with decay
        if len(base_curve) < months:
            last_rate = base_curve[-1]
            decay = 0.98  # Monthly decay factor
            extension = [last_rate * (decay ** i) for i in range(1, months - len(base_curve) + 1)]
            return np.array(base_curve + extension)
        return np.array(base_curve[:months])
    
    def calculate_ltv_per_cohort(self, cohort_year: int, scenario: str = 'base') -> Dict:
        """
        Calculate Lifetime Value for a cohort
        
        Formula:
        LTV = Σ(ARPU_monthly × Gross_Margin × Retention_rate_t) / (1 + monthly_discount_rate)^t
        
        Returns: Dict with LTV, contributing revenue, gross profit
        """
        config = self.assumptions['model_config']
        cust_econ = self.assumptions['customer_economics']
        valuation = self.assumptions['valuation']
        
        # Apply scenario multipliers
        scenario_mult = self.assumptions['scenarios'][scenario]
        
        # Base monthly ARPU with growth
        base_arpu = cust_econ['arpu_monthly']
        arpu_growth = scenario_mult.get('arpu_growth_yoy', cust_econ['arpu_growth_yoy'])
        
        # ARPU for this cohort's starting year
        arpu_monthly = base_arpu * ((1 + arpu_growth) ** (cohort_year - 1))
        
        # Gross margin
        gross_margin = scenario_mult.get('gross_margin', cust_econ['gross_margin'])
        
        # Monthly discount rate
        wacc_annual = valuation['discount_rate']
        monthly_discount = (1 + wacc_annual) ** (1/12) - 1
        
        # Retention curve
        retention_curve = self.calculate_retention_curve(36)
        retention_mult = scenario_mult.get('retention_multiplier', 1.0)
        retention_curve = retention_curve * retention_mult
        
        # Calculate LTV over 36 months
        ltv = 0
        monthly_contributions = []
        
        for month in range(36):
            retention = retention_curve[month]
            monthly_gp = arpu_monthly * gross_margin * retention
            discount_factor = (1 + monthly_discount) ** month
            pv_monthly = monthly_gp / discount_factor
            ltv += pv_monthly
            monthly_contributions.append({
                'month': month,
                'retention': retention,
                'monthly_gp': monthly_gp,
                'pv': pv_monthly
            })
        
        return {
            'ltv': ltv,
            'arpu_monthly': arpu_monthly,
            'gross_margin': gross_margin,
            'total_undiscounted_gp': sum(c['monthly_gp'] for c in monthly_contributions),
            'monthly_detail': monthly_contributions
        }
    
    def calculate_blended_cac(self, scenario: str = 'base') -> float:
        """
        Calculate blended Customer Acquisition Cost across channels
        
        Formula:
        Blended_CAC = Σ(CAC_channel × Channel_Mix_%)
        """
        acquisition = self.assumptions['acquisition']
        cac_by_channel = acquisition['cac_by_channel']
        channel_mix = acquisition['channel_mix']
        
        # Apply scenario multiplier
        scenario_mult = self.assumptions['scenarios'][scenario]
        cac_mult = scenario_mult.get('cac_multiplier', 1.0)
        
        blended_cac = sum(cac_by_channel[ch] * channel_mix[ch] for ch in channel_mix)
        
        return blended_cac * cac_mult
    
    def build_cohort_schedule(self, scenario: str = 'base') -> pd.DataFrame:
        """
        Build cohort schedule showing customers by year and cohort
        
        Columns: Year, Cohort_Y1, Cohort_Y2, ..., Total_Active_Customers
        """
        config = self.assumptions['model_config']
        cust_econ = self.assumptions['customer_economics']
        
        years = config['forecast_years']
        starting_customers = cust_econ['starting_customers']
        new_customers = cust_econ['new_customers_per_year']
        
        # Apply scenario multiplier
        scenario_mult = self.assumptions['scenarios'][scenario]
        cust_mult = scenario_mult.get('new_customers_multiplier', 1.0)
        
        # Retention curve (annual approximation)
        retention_curve = self.calculate_retention_curve(60)  # 5 years of months
        retention_mult = scenario_mult.get('retention_multiplier', 1.0)
        
        cohorts = []
        
        # Year 0 cohort (starting customers)
        cohort_data = {'cohort': 'Y0', 'initial_size': starting_customers}
        for year in range(1, years + 1):
            # Approximate annual retention (geometric mean of 12 months)
            months_old = year * 12
            if months_old < len(retention_curve):
                retention = retention_curve[months_old] * retention_mult
            else:
                retention = retention_curve[-1] * retention_mult * (0.95 ** (months_old - len(retention_curve)))
            
            cohort_data[f'active_y{year}'] = starting_customers * retention
        cohorts.append(cohort_data)
        
        # New cohorts each year
        for cohort_year in range(1, years + 1):
            new_cust = new_customers[cohort_year - 1] * cust_mult
            cohort_data = {'cohort': f'Y{cohort_year}', 'initial_size': new_cust}
            
            for year in range(cohort_year, years + 1):
                age_in_years = year - cohort_year
                months_old = age_in_years * 12
                
                if months_old < len(retention_curve):
                    retention = retention_curve[months_old] * retention_mult
                else:
                    retention = retention_curve[-1] * retention_mult * (0.95 ** (months_old - len(retention_curve)))
                
                cohort_data[f'active_y{year}'] = new_cust * retention
            
            # Fill earlier years with 0
            for year in range(1, cohort_year):
                cohort_data[f'active_y{year}'] = 0
                
            cohorts.append(cohort_data)
        
        df = pd.DataFrame(cohorts)
        
        # Add total active customers per year
        totals = {'cohort': 'TOTAL', 'initial_size': 0}
        for year in range(1, years + 1):
            totals[f'active_y{year}'] = df[f'active_y{year}'].sum()
        
        df = pd.concat([df, pd.DataFrame([totals])], ignore_index=True)
        
        return df
    
    def build_revenue_model(self, cohort_df: pd.DataFrame, scenario: str = 'base') -> pd.DataFrame:
        """
        Build revenue projection
        
        Formula:
        Revenue_year = Σ(Active_Customers_cohort × ARPU_year)
        """
        config = self.assumptions['model_config']
        cust_econ = self.assumptions['customer_economics']
        
        years = config['forecast_years']
        base_arpu_annual = cust_econ['arpu_monthly'] * 12
        
        # Apply scenario
        scenario_mult = self.assumptions['scenarios'][scenario]
        arpu_growth = scenario_mult.get('arpu_growth_yoy', cust_econ['arpu_growth_yoy'])
        
        revenue_data = []
        
        for year in range(1, years + 1):
            arpu_year = base_arpu_annual * ((1 + arpu_growth) ** (year - 1))
            active_customers = cohort_df[cohort_df['cohort'] == 'TOTAL'][f'active_y{year}'].values[0]
            revenue = active_customers * arpu_year
            
            revenue_data.append({
                'year': year,
                'active_customers': active_customers,
                'arpu_annual': arpu_year,
                'revenue': revenue
            })
        
        return pd.DataFrame(revenue_data)
    
    def build_cost_model(self, revenue_df: pd.DataFrame, cohort_df: pd.DataFrame, 
                        scenario: str = 'base') -> pd.DataFrame:
        """
        Build complete cost structure with India-specific elements
        
        Costs include:
        - CAC (customer acquisition)
        - Marketing & S&M
        - G&A (fixed + variable)
        - R&D
        - Fulfillment (zone-wise)
        - Payment gateway (mix-based)
        - COD charges
        - RTO costs
        - GST impact
        """
        opex = self.assumptions['operating_costs']
        india_costs = self.assumptions['india_specific_costs']
        cust_econ = self.assumptions['customer_economics']
        
        # Scenario multipliers
        scenario_mult = self.assumptions['scenarios'][scenario]
        gross_margin = scenario_mult.get('gross_margin', cust_econ['gross_margin'])
        cod_mix = scenario_mult.get('cod_mix', opex['cod_order_mix'])
        rto_rate = scenario_mult.get('rto_rate', opex['rto_rate'])
        
        cost_data = []
        
        for idx, row in revenue_df.iterrows():
            year = row['year']
            revenue = row['revenue']
            active_customers = row['active_customers']
            
            # Calculate orders
            orders_per_customer = opex['orders_per_customer_annual']
            total_orders = active_customers * orders_per_customer
            
            # Gross profit
            gross_profit = revenue * gross_margin
            
            # CAC spend (new customers this year)
            if year == 1:
                # Year 1 includes starting customers
                new_cust = cust_econ['new_customers_per_year'][0] * scenario_mult['new_customers_multiplier']
            else:
                cohort_row = cohort_df[cohort_df['cohort'] == f'Y{year}']
                if not cohort_row.empty:
                    new_cust = cohort_row['initial_size'].values[0]
                else:
                    new_cust = 0
            
            blended_cac = self.calculate_blended_cac(scenario)
            cac_spend = new_cust * blended_cac
            
            # Marketing & S&M
            marketing_sm = revenue * opex['marketing_sm_pct_revenue'] + cac_spend
            
            # G&A
            ga = opex['ga_fixed_annual'] + (revenue * opex['ga_variable_pct_revenue'])
            
            # R&D
            rd = revenue * opex['rd_pct_revenue']
            
            # Fulfillment (zone-wise weighted average)
            logistics_zones = india_costs['logistics_zones']
            weighted_fulfillment = sum(
                zone['cost_per_order'] * zone['order_mix'] 
                for zone in logistics_zones.values()
            )
            fulfillment_cost = total_orders * weighted_fulfillment
            
            # Payment gateway costs (mix-based)
            payment_mix = india_costs['payment_mix']
            weighted_payment_fee = sum(
                payment['fee_pct'] * payment['share']
                for payment in payment_mix.values()
            )
            payment_cost = revenue * weighted_payment_fee
            
            # COD specific costs
            cod_orders = total_orders * cod_mix
            cod_cost = cod_orders * (revenue / total_orders) * 0.045  # COD handling fee
            
            # RTO costs
            rto_orders = total_orders * rto_rate
            rto_cost = rto_orders * opex['rto_cost_per_order']
            
            # Total OPEX
            total_opex = marketing_sm + ga + rd + fulfillment_cost + payment_cost + cod_cost + rto_cost
            
            # EBITDA
            ebitda = gross_profit - total_opex
            
            cost_data.append({
                'year': year,
                'revenue': revenue,
                'gross_profit': gross_profit,
                'gross_margin_pct': (gross_profit / revenue) * 100,
                'cac_spend': cac_spend,
                'marketing_sm': marketing_sm,
                'ga': ga,
                'rd': rd,
                'fulfillment': fulfillment_cost,
                'payment_gateway': payment_cost,
                'cod_cost': cod_cost,
                'rto_cost': rto_cost,
                'total_opex': total_opex,
                'ebitda': ebitda,
                'ebitda_margin_pct': (ebitda / revenue) * 100,
                'total_orders': total_orders,
                'cod_orders': cod_orders,
                'rto_orders': rto_orders
            })
        
        return pd.DataFrame(cost_data)
    
    def build_fcf_model(self, cost_df: pd.DataFrame) -> pd.DataFrame:
        """
        Build Free Cash Flow model
        
        Formula:
        FCF = NOPAT + Depreciation - CapEx - Δ Net Working Capital
        
        Where:
        NOPAT = EBIT × (1 - Tax_Rate)
        """
        capex_wc = self.assumptions['capex_wc']
        valuation = self.assumptions['valuation']
        
        tax_rate = valuation['wacc_build']['tax_rate']
        capex_pct = capex_wc['capex_pct_revenue']
        depreciation_rate = capex_wc['depreciation_pct_capex']
        nwc_days = capex_wc['nwc_days_revenue']
        
        fcf_data = []
        prev_nwc = 0
        
        for idx, row in cost_df.iterrows():
            year = row['year']
            revenue = row['revenue']
            ebitda = row['ebitda']
            
            # CapEx
            capex = revenue * capex_pct
            
            # Depreciation
            depreciation = capex * depreciation_rate
            
            # EBIT
            ebit = ebitda - depreciation
            
            # NOPAT
            nopat = ebit * (1 - tax_rate)
            
            # Net Working Capital
            nwc = (revenue * nwc_days) / 365
            nwc_change = nwc - prev_nwc
            prev_nwc = nwc
            
            # Unlevered Free Cash Flow
            fcf = nopat + depreciation - capex - nwc_change
            
            fcf_data.append({
                'year': year,
                'revenue': revenue,
                'ebitda': ebitda,
                'depreciation': depreciation,
                'ebit': ebit,
                'tax': ebit * tax_rate,
                'nopat': nopat,
                'add_depreciation': depreciation,
                'less_capex': capex,
                'less_nwc_change': nwc_change,
                'fcf': fcf,
                'nwc_balance': nwc
            })
        
        return pd.DataFrame(fcf_data)
    
    def calculate_dcf_valuation(self, fcf_df: pd.DataFrame, 
                               terminal_method: str = 'gordon') -> Dict:
        """
        Calculate DCF valuation with terminal value
        
        Terminal Value Methods:
        1. Gordon Growth: TV = FCF_final × (1 + g) / (WACC - g)
        2. Exit Multiple: TV = EBITDA_final × Multiple
        
        Returns: Dict with enterprise value, equity value, sensitivity data
        """
        valuation = self.assumptions['valuation']
        
        wacc = valuation['discount_rate']
        terminal_growth = valuation['terminal_growth_rate']
        terminal_multiple = valuation['terminal_ebitda_multiple']
        net_debt = valuation['net_debt']
        
        # PV of FCFs
        fcf_df['discount_factor'] = (1 + wacc) ** fcf_df['year']
        fcf_df['pv_fcf'] = fcf_df['fcf'] / fcf_df['discount_factor']
        
        sum_pv_fcf = fcf_df['pv_fcf'].sum()
        
        # Terminal Value
        final_year = fcf_df.iloc[-1]
        final_fcf = final_year['fcf']
        final_ebitda = final_year['ebitda']
        
        if terminal_method == 'gordon':
            terminal_value = (final_fcf * (1 + terminal_growth)) / (wacc - terminal_growth)
        else:  # multiple
            terminal_value = final_ebitda * terminal_multiple
        
        # PV of Terminal Value
        terminal_pv = terminal_value / ((1 + wacc) ** len(fcf_df))
        
        # Enterprise Value
        enterprise_value = sum_pv_fcf + terminal_pv
        
        # Equity Value
        equity_value = enterprise_value - net_debt
        
        return {
            'sum_pv_fcf': sum_pv_fcf,
            'terminal_value': terminal_value,
            'terminal_pv': terminal_pv,
            'enterprise_value': enterprise_value,
            'equity_value': equity_value,
            'wacc': wacc,
            'terminal_method': terminal_method,
            'fcf_detail': fcf_df
        }
    
    def calculate_kpis(self, cohort_df: pd.DataFrame, revenue_df: pd.DataFrame,
                      cost_df: pd.DataFrame, dcf_result: Dict, 
                      scenario: str = 'base') -> pd.DataFrame:
        """
        Calculate key performance indicators
        
        KPIs:
        - LTV:CAC ratio
        - CAC payback period (months)
        - Gross margin
        - EBITDA margin
        - FCF margin
        - IRR
        - NPV
        """
        kpi_data = []
        
        blended_cac = self.calculate_blended_cac(scenario)
        
        for year in range(1, len(revenue_df) + 1):
            # LTV for cohort starting in this year
            ltv_calc = self.calculate_ltv_per_cohort(year, scenario)
            ltv = ltv_calc['ltv']
            
            # LTV:CAC
            ltv_cac_ratio = ltv / blended_cac if blended_cac > 0 else 0
            
            # CAC payback (months)
            monthly_gp = ltv_calc['arpu_monthly'] * ltv_calc['gross_margin']
            retention_m1 = self.calculate_retention_curve()[1]  # Month 1 retention
            payback_months = blended_cac / (monthly_gp * retention_m1) if monthly_gp > 0 else 0
            
            # Get margin data
            cost_row = cost_df[cost_df['year'] == year].iloc[0]
            
            kpi_data.append({
                'year': year,
                'ltv': ltv,
                'cac': blended_cac,
                'ltv_cac_ratio': ltv_cac_ratio,
                'cac_payback_months': payback_months,
                'gross_margin_pct': cost_row['gross_margin_pct'],
                'ebitda_margin_pct': cost_row['ebitda_margin_pct'],
                'fcf_margin_pct': (dcf_result['fcf_detail'][dcf_result['fcf_detail']['year'] == year]['fcf'].values[0] / 
                                  cost_row['revenue']) * 100
            })
        
        kpi_df = pd.DataFrame(kpi_data)
        
        # Add summary metrics
        summary = {
            'metric': ['Enterprise Value (Cr)', 'Equity Value (Cr)', 'WACC (%)', 
                      'Avg LTV:CAC', 'Avg Payback (months)', 'Avg EBITDA Margin (%)'],
            'value': [
                dcf_result['enterprise_value'] / 10000000,
                dcf_result['equity_value'] / 10000000,
                dcf_result['wacc'] * 100,
                kpi_df['ltv_cac_ratio'].mean(),
                kpi_df['cac_payback_months'].mean(),
                kpi_df['ebitda_margin_pct'].mean()
            ]
        }
        
        return kpi_df, pd.DataFrame(summary)
    
    def generate_model(self, scenario: str = 'base', 
                      terminal_method: str = 'gordon') -> Dict[str, pd.DataFrame]:
        """
        Main entry point: Generate complete DCF model
        
        Returns: Dictionary of all DataFrames
        """
        print(f"Generating India E-commerce DCF Model...")
        print(f"Scenario: {scenario.upper()}, Terminal Method: {terminal_method}")
        
        # 1. Cohort Schedule
        print("Building cohort schedule...")
        cohort_df = self.build_cohort_schedule(scenario)
        
        # 2. Revenue Model
        print("Building revenue projections...")
        revenue_df = self.build_revenue_model(cohort_df, scenario)
        
        # 3. Cost Model
        print("Building cost structure...")
        cost_df = self.build_cost_model(revenue_df, cohort_df, scenario)
        
        # 4. FCF Model
        print("Calculating free cash flows...")
        fcf_df = self.build_fcf_model(cost_df)
        
        # 5. DCF Valuation
        print("Performing DCF valuation...")
        dcf_result = self.calculate_dcf_valuation(fcf_df, terminal_method)
        
        # 6. KPIs
        print("Calculating KPIs...")
        kpi_df, summary_df = self.calculate_kpis(cohort_df, revenue_df, cost_df, 
                                                 dcf_result, scenario)
        
        # Store results
        self.results = {
            'cohort_schedule': cohort_df,
            'revenue_projection': revenue_df,
            'cost_structure': cost_df,
            'fcf_schedule': fcf_df,
            'dcf_valuation': dcf_result['fcf_detail'],
            'kpis': kpi_df,
            'summary': summary_df,
            'valuation_output': pd.DataFrame([{
                'metric': k,
                'value': v
            } for k, v in dcf_result.items() if k != 'fcf_detail'])
        }
        
        print(f"\n✓ Model generation complete!")
        print(f"  Enterprise Value: ₹{dcf_result['enterprise_value']/10000000:.1f} Crores")
        print(f"  Equity Value: ₹{dcf_result['equity_value']/10000000:.1f} Crores")
        print(f"  Avg LTV:CAC: {kpi_df['ltv_cac_ratio'].mean():.2f}x")
        
        return self.results
    
    def export_to_csv(self, output_dir: str = '.'):
        """Export all DataFrames to CSV files"""
        if not self.results:
            print("Error: Run generate_model() first")
            return
        
        for name, df in self.results.items():
            if isinstance(df, pd.DataFrame):
                filepath = f"{output_dir}/{name}.csv"
                df.to_csv(filepath, index=False)
                print(f"Exported: {filepath}")


# Example usage and testing
if __name__ == "__main__":
    # Load assumptions (in practice, load from JSON file)
    assumptions_json = '''
    {
      "model_config": {"currency": "INR", "forecast_years": 5, "monthly_cohort_detail": true},
      "customer_economics": {"starting_customers": 50000, "new_customers_per_year": [75000, 95000, 120000, 150000, 180000],
                            "arpu_monthly": 1200, "arpu_growth_yoy": 0.08, "gross_margin": 0.58},
      "retention_curve_monthly": [1.00, 0.82, 0.71, 0.64, 0.59, 0.55, 0.52, 0.49, 0.47, 0.45, 0.43, 0.42],
      "acquisition": {"blended_cac": 745, "cac_by_channel": {"paid_search_google": 950, "paid_social_meta": 750},
                     "channel_mix": {"paid_search_google": 0.25, "paid_social_meta": 0.20}},
      "operating_costs": {"marketing_sm_pct_revenue": 0.28, "ga_fixed_annual": 35000000, "ga_variable_pct_revenue": 0.09,
                         "rd_pct_revenue": 0.10, "fulfillment_per_order": 65, "orders_per_customer_annual": 9.6,
                         "cod_order_mix": 0.35, "rto_rate": 0.12, "rto_cost_per_order": 85},
      "india_specific_costs": {
        "logistics_zones": {"metro": {"cost_per_order": 55, "order_mix": 0.45},
                           "tier1": {"cost_per_order": 65, "order_mix": 0.30},
                           "tier2_3": {"cost_per_order": 85, "order_mix": 0.25}},
        "payment_mix": {"upi": {"share": 0.40, "fee_pct": 0.000}, "cards": {"share": 0.25, "fee_pct": 0.020},
                       "wallet": {"share": 0.15, "fee_pct": 0.015}, "cod": {"share": 0.15, "fee_pct": 0.045}}},
      "capex_wc": {"capex_pct_revenue": 0.06, "nwc_days_revenue": 22, "depreciation_pct_capex": 0.25},
      "valuation": {"discount_rate": 0.1724, "terminal_growth_rate": 0.08, "terminal_ebitda_multiple": 10.0,
                   "net_debt": -25000000, "wacc_build": {"tax_rate": 0.2496}},
      "scenarios": {"bear": {"new_customers_multiplier": 0.65, "arpu_growth_yoy": 0.03, "gross_margin": 0.52,
                            "retention_multiplier": 0.88, "cac_multiplier": 1.35, "cod_mix": 0.45, "rto_rate": 0.18},
                   "base": {"new_customers_multiplier": 1.00, "arpu_growth_yoy": 0.08, "gross_margin": 0.58,
                           "retention_multiplier": 1.00, "cac_multiplier": 1.00, "cod_mix": 0.35, "rto_rate": 0.12},
                   "bull": {"new_customers_multiplier": 1.40, "arpu_growth_yoy": 0.12, "gross_margin": 0.63,
                           "retention_multiplier": 1.12, "cac_multiplier": 0.80, "cod_mix": 0.22, "rto_rate": 0.08}}
    }
    '''
    
    assumptions = json.loads(assumptions_json)
    
    # Create model instance
    model = IndiaEcommerceDCF(assumptions)
    
    # Generate complete model
    results = model.generate_model(scenario='base', terminal_method='gordon')
    
    # Export to CSV
    model.export_to_csv(output_dir='./output')
    
    print("\n" + "="*60)
    print("MODEL SUMMARY")
    print("="*60)
    print(results['summary'].to_string(index=False))
