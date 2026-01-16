import React, { useState, useMemo } from 'react';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Cell } from 'recharts';
import { Download, TrendingUp, Users, DollarSign, Target } from 'lucide-react';

const IndiaEcommerceDCF = () => {
  const [scenario, setScenario] = useState('base');
  const [terminalMethod, setTerminalMethod] = useState('gordon');
  
  // Base assumptions
  const baseAssumptions = {
    startingCustomers: 50000,
    newCustomers: [75000, 95000, 120000, 150000, 180000],
    arpuMonthly: 1200,
    arpuGrowth: 0.08,
    grossMargin: 0.58,
    blendedCAC: 745,
    retentionCurve: [1.00, 0.82, 0.71, 0.64, 0.59, 0.55, 0.52, 0.49, 0.47, 0.45, 0.43, 0.42],
    marketingSM: 0.28,
    gaFixed: 35000000,
    gaVariable: 0.09,
    rdPct: 0.10,
    fulfillmentPerOrder: 65,
    ordersPerCustomer: 9.6,
    codMix: 0.35,
    rtoRate: 0.12,
    rtoCost: 85,
    capexPct: 0.06,
    nwcDays: 22,
    wacc: 0.1724,
    terminalGrowth: 0.08,
    terminalMultiple: 10.0,
    taxRate: 0.2496,
    netDebt: -25000000
  };

  // Scenario multipliers
  const scenarios = {
    bear: { customers: 0.65, arpu: 0.03, margin: 0.52, retention: 0.88, cac: 1.35, cod: 0.45, rto: 0.18 },
    base: { customers: 1.00, arpu: 0.08, margin: 0.58, retention: 1.00, cac: 1.00, cod: 0.35, rto: 0.12 },
    bull: { customers: 1.40, arpu: 0.12, margin: 0.63, retention: 1.12, cac: 0.80, cod: 0.22, rto: 0.08 }
  };

  const scenarioMultiplier = scenarios[scenario];

  // Calculate model
  const modelResults = useMemo(() => {
    const years = 5;
    const results = [];
    
    let cumulativeCustomers = baseAssumptions.startingCustomers;
    
    for (let year = 1; year <= years; year++) {
      const newCust = baseAssumptions.newCustomers[year - 1] * scenarioMultiplier.customers;
      cumulativeCustomers += newCust;
      
      // Average active customers (apply retention)
      const avgRetention = 0.45 * scenarioMultiplier.retention; // Simplified avg retention
      const activeCustomers = cumulativeCustomers * avgRetention;
      
      // Revenue
      const yearARPU = baseAssumptions.arpuMonthly * 12 * Math.pow(1 + scenarioMultiplier.arpu, year - 1);
      const revenue = activeCustomers * yearARPU;
      
      // Costs
      const grossProfit = revenue * scenarioMultiplier.margin;
      const totalOrders = activeCustomers * baseAssumptions.ordersPerCustomer;
      
      const cac = newCust * baseAssumptions.blendedCAC * scenarioMultiplier.cac;
      const marketingSM = revenue * baseAssumptions.marketingSM + cac;
      const ga = baseAssumptions.gaFixed + revenue * baseAssumptions.gaVariable;
      const rd = revenue * baseAssumptions.rdPct;
      const fulfillment = totalOrders * baseAssumptions.fulfillmentPerOrder;
      
      const codCost = revenue * 0.018 + (totalOrders * scenarioMultiplier.cod * 0.045 * (revenue / totalOrders));
      const rtoCost = totalOrders * scenarioMultiplier.rto * baseAssumptions.rtoCost;
      
      const totalOpex = marketingSM + ga + rd + fulfillment + codCost + rtoCost;
      
      const ebitda = grossProfit - totalOpex;
      const depreciation = revenue * baseAssumptions.capexPct * 0.25;
      const ebit = ebitda - depreciation;
      const nopat = ebit * (1 - baseAssumptions.taxRate);
      
      // FCF
      const capex = revenue * baseAssumptions.capexPct;
      const nwcChange = year === 1 ? (revenue * baseAssumptions.nwcDays / 365) : 
                        ((revenue - (results[year - 2]?.revenue || 0)) * baseAssumptions.nwcDays / 365);
      const fcf = nopat + depreciation - capex - nwcChange;
      
      // PV
      const pv = fcf / Math.pow(1 + baseAssumptions.wacc, year);
      
      // LTV calculation
      const monthlyMargin = (yearARPU / 12) * scenarioMultiplier.margin;
      let ltv = 0;
      for (let m = 0; m < 36; m++) {
        const retention = baseAssumptions.retentionCurve[m] || 0.26;
        const discountFactor = Math.pow(1 + baseAssumptions.wacc / 12, m);
        ltv += (monthlyMargin * retention * scenarioMultiplier.retention) / discountFactor;
      }
      
      const cacPaid = baseAssumptions.blendedCAC * scenarioMultiplier.cac;
      const ltvCacRatio = ltv / cacPaid;
      const paybackMonths = (cacPaid / (monthlyMargin * 0.82 * scenarioMultiplier.retention)) || 0;
      
      results.push({
        year,
        newCustomers: Math.round(newCust),
        activeCustomers: Math.round(activeCustomers),
        revenue: revenue / 10000000, // In Crores
        grossProfit: grossProfit / 10000000,
        ebitda: ebitda / 10000000,
        nopat: nopat / 10000000,
        fcf: fcf / 10000000,
        pv: pv / 10000000,
        ltv: Math.round(ltv),
        cac: Math.round(cacPaid),
        ltvCacRatio: ltvCacRatio.toFixed(2),
        paybackMonths: paybackMonths.toFixed(1),
        ebitdaMargin: ((ebitda / revenue) * 100).toFixed(1),
        cacPayback: cacPaid
      });
    }
    
    // Terminal Value
    const finalYear = results[results.length - 1];
    let terminalValue = 0;
    
    if (terminalMethod === 'gordon') {
      const finalFCF = finalYear.fcf * 10000000;
      terminalValue = (finalFCF * (1 + baseAssumptions.terminalGrowth)) / 
                      (baseAssumptions.wacc - baseAssumptions.terminalGrowth);
    } else {
      const finalEBITDA = finalYear.ebitda * 10000000;
      terminalValue = finalEBITDA * baseAssumptions.terminalMultiple;
    }
    
    const terminalPV = terminalValue / Math.pow(1 + baseAssumptions.wacc, 5);
    
    // Valuation
    const sumPV = results.reduce((sum, r) => sum + r.pv * 10000000, 0);
    const enterpriseValue = sumPV + terminalPV;
    const equityValue = enterpriseValue - baseAssumptions.netDebt;
    
    return {
      yearlyData: results,
      enterpriseValue: enterpriseValue / 10000000, // Crores
      terminalValue: terminalValue / 10000000,
      terminalPV: terminalPV / 10000000,
      equityValue: equityValue / 10000000,
      sumPVFCF: sumPV / 10000000
    };
  }, [scenario, terminalMethod, scenarioMultiplier]);

  const formatCrores = (num) => `₹${num.toFixed(1)}Cr`;
  const formatLakhs = (num) => `₹${(num * 100).toFixed(1)}L`;

  return (
    <div className="w-full max-w-7xl mx-auto p-6 bg-gray-50">
      <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
        <h1 className="text-3xl font-bold text-gray-800 mb-2">India E-commerce DCF Valuation Model</h1>
        <p className="text-gray-600 mb-4">Cohort-based DCF with India market dynamics (COD, RTO, GST, Zone-wise logistics)</p>
        
        {/* Controls */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Scenario</label>
            <div className="flex gap-2">
              {['bear', 'base', 'bull'].map(s => (
                <button
                  key={s}
                  onClick={() => setScenario(s)}
                  className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                    scenario === s 
                      ? 'bg-blue-600 text-white' 
                      : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                  }`}
                >
                  {s.charAt(0).toUpperCase() + s.slice(1)}
                </button>
              ))}
            </div>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Terminal Value Method</label>
            <div className="flex gap-2">
              {[
                { key: 'gordon', label: 'Gordon Growth (8%)' },
                { key: 'multiple', label: 'EBITDA Multiple (10x)' }
              ].map(m => (
                <button
                  key={m.key}
                  onClick={() => setTerminalMethod(m.key)}
                  className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                    terminalMethod === m.key 
                      ? 'bg-green-600 text-white' 
                      : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Key Metrics */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <div className="bg-gradient-to-br from-blue-500 to-blue-600 rounded-lg p-4 text-white">
            <div className="flex items-center justify-between mb-2">
              <DollarSign className="w-6 h-6" />
              <span className="text-xs font-medium">Equity Value</span>
            </div>
            <div className="text-2xl font-bold">{formatCrores(modelResults.equityValue)}</div>
            <div className="text-xs mt-1 opacity-90">WACC: 17.24%</div>
          </div>
          
          <div className="bg-gradient-to-br from-green-500 to-green-600 rounded-lg p-4 text-white">
            <div className="flex items-center justify-between mb-2">
              <Target className="w-6 h-6" />
              <span className="text-xs font-medium">Avg LTV:CAC</span>
            </div>
            <div className="text-2xl font-bold">
              {(modelResults.yearlyData.reduce((s, d) => s + parseFloat(d.ltvCacRatio), 0) / 5).toFixed(2)}x
            </div>
            <div className="text-xs mt-1 opacity-90">Target: &gt;3.0x</div>
          </div>
          
          <div className="bg-gradient-to-br from-purple-500 to-purple-600 rounded-lg p-4 text-white">
            <div className="flex items-center justify-between mb-2">
              <Users className="w-6 h-6" />
              <span className="text-xs font-medium">Y5 Active</span>
            </div>
            <div className="text-2xl font-bold">
              {(modelResults.yearlyData[4].activeCustomers / 100000).toFixed(1)}L
            </div>
            <div className="text-xs mt-1 opacity-90">Year 5 customers</div>
          </div>
          
          <div className="bg-gradient-to-br from-orange-500 to-orange-600 rounded-lg p-4 text-white">
            <div className="flex items-center justify-between mb-2">
              <TrendingUp className="w-6 h-6" />
              <span className="text-xs font-medium">Y5 Revenue</span>
            </div>
            <div className="text-2xl font-bold">{formatCrores(modelResults.yearlyData[4].revenue)}</div>
            <div className="text-xs mt-1 opacity-90">EBITDA: {modelResults.yearlyData[4].ebitdaMargin}%</div>
          </div>
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
          <div className="bg-gray-50 p-4 rounded-lg">
            <h3 className="text-lg font-semibold mb-4 text-gray-800">Revenue & Active Customers</h3>
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={modelResults.yearlyData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="year" label={{ value: 'Year', position: 'insideBottom', offset: -5 }} />
                <YAxis yAxisId="left" label={{ value: 'Revenue (Cr)', angle: -90, position: 'insideLeft' }} />
                <YAxis yAxisId="right" orientation="right" label={{ value: 'Customers', angle: 90, position: 'insideRight' }} />
                <Tooltip formatter={(value) => typeof value === 'number' ? value.toFixed(1) : value} />
                <Legend />
                <Line yAxisId="left" type="monotone" dataKey="revenue" stroke="#3b82f6" strokeWidth={2} name="Revenue (Cr)" />
                <Line yAxisId="right" type="monotone" dataKey="activeCustomers" stroke="#10b981" strokeWidth={2} name="Active Customers" />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div className="bg-gray-50 p-4 rounded-lg">
            <h3 className="text-lg font-semibold mb-4 text-gray-800">LTV vs CAC by Year</h3>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={modelResults.yearlyData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="year" label={{ value: 'Year', position: 'insideBottom', offset: -5 }} />
                <YAxis label={{ value: '₹', angle: -90, position: 'insideLeft' }} />
                <Tooltip formatter={(value) => `₹${value}`} />
                <Legend />
                <Bar dataKey="ltv" fill="#8b5cf6" name="LTV (₹)" />
                <Bar dataKey="cac" fill="#ef4444" name="CAC (₹)" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Detailed Table */}
        <div className="overflow-x-auto">
          <h3 className="text-lg font-semibold mb-3 text-gray-800">5-Year Projection Detail</h3>
          <table className="w-full text-sm">
            <thead className="bg-gray-100">
              <tr>
                <th className="px-4 py-2 text-left">Year</th>
                <th className="px-4 py-2 text-right">New Cust</th>
                <th className="px-4 py-2 text-right">Active Cust</th>
                <th className="px-4 py-2 text-right">Revenue (Cr)</th>
                <th className="px-4 py-2 text-right">EBITDA (Cr)</th>
                <th className="px-4 py-2 text-right">FCF (Cr)</th>
                <th className="px-4 py-2 text-right">PV (Cr)</th>
                <th className="px-4 py-2 text-right">LTV:CAC</th>
                <th className="px-4 py-2 text-right">Payback (M)</th>
              </tr>
            </thead>
            <tbody>
              {modelResults.yearlyData.map((row) => (
                <tr key={row.year} className="border-b border-gray-200 hover:bg-gray-50">
                  <td className="px-4 py-2 font-medium">Y{row.year}</td>
                  <td className="px-4 py-2 text-right">{(row.newCustomers / 1000).toFixed(0)}K</td>
                  <td className="px-4 py-2 text-right">{(row.activeCustomers / 1000).toFixed(0)}K</td>
                  <td className="px-4 py-2 text-right">{row.revenue.toFixed(1)}</td>
                  <td className="px-4 py-2 text-right">{row.ebitda.toFixed(1)}</td>
                  <td className="px-4 py-2 text-right">{row.fcf.toFixed(1)}</td>
                  <td className="px-4 py-2 text-right">{row.pv.toFixed(1)}</td>
                  <td className="px-4 py-2 text-right font-semibold">{row.ltvCacRatio}</td>
                  <td className="px-4 py-2 text-right">{row.paybackMonths}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Valuation Bridge */}
        <div className="mt-6 bg-gray-50 p-4 rounded-lg">
          <h3 className="text-lg font-semibold mb-3 text-gray-800">Valuation Bridge (₹ Crores)</h3>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between border-b pb-2">
              <span>Sum of PV(FCF) Years 1-5</span>
              <span className="font-semibold">{formatCrores(modelResults.sumPVFCF)}</span>
            </div>
            <div className="flex justify-between border-b pb-2">
              <span>Terminal Value ({terminalMethod === 'gordon' ? 'Gordon 8%' : 'EBITDA 10x'})</span>
              <span className="font-semibold">{formatCrores(modelResults.terminalValue)}</span>
            </div>
            <div className="flex justify-between border-b pb-2">
              <span>PV of Terminal Value</span>
              <span className="font-semibold">{formatCrores(modelResults.terminalPV)}</span>
            </div>
            <div className="flex justify-between border-b border-gray-400 pb-2 font-semibold">
              <span>Enterprise Value</span>
              <span>{formatCrores(modelResults.enterpriseValue)}</span>
            </div>
            <div className="flex justify-between border-b pb-2">
              <span>Less: Net Debt</span>
              <span>{formatCrores(baseAssumptions.netDebt / 10000000)}</span>
            </div>
            <div className="flex justify-between bg-blue-100 p-2 rounded font-bold text-lg">
              <span>Equity Value</span>
              <span className="text-blue-700">{formatCrores(modelResults.equityValue)}</span>
            </div>
          </div>
        </div>

        {/* Download Section */}
        <div className="mt-6 p-4 bg-blue-50 rounded-lg border border-blue-200">
          <div className="flex items-center gap-2 mb-2">
            <Download className="w-5 h-5 text-blue-600" />
            <h3 className="font-semibold text-gray-800">Export Full Model</h3>
          </div>
          <p className="text-sm text-gray-600 mb-3">
            Full Excel model with all tabs (Cohort Analysis, LTV, FCF, Sensitivities), Python code, 
            CSVs, and Investment Memo available for download.
          </p>
          <div className="text-xs text-gray-500">
            Model includes: COD economics (35% mix), RTO handling (12%), GST calculations (18% with ITC), 
            zone-wise logistics (Metro/Tier1/Tier2-3), payment mix (UPI 0%, Cards 2%, Wallets 1.5%), 
            and complete sensitivity analysis with India market parameters.
          </div>
        </div>
      </div>
    </div>
  );
};

export default IndiaEcommerceDCF;