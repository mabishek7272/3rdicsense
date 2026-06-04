import React, { useState } from 'react';
import { Users, CreditCard, Activity, ArrowUpRight, Search, Zap, Cpu, BellRing } from 'lucide-react';
import { Button } from './ui/button';
import { Badge } from './ui/badge';

// Mock Data structure based on the HTML prototype
const MOCK_CUSTOMERS = [
  { id: '1', name: 'Metro Health Hospital', type: 'Enterprise', cameras: 412, health: 98, status: 'Active', mrr: '$4,120' },
  { id: '2', name: 'Stellar Logistics Hub', type: 'Industrial', cameras: 85, health: 92, status: 'Active', mrr: '$850' },
  { id: '3', name: 'Pioneer Retail Plaza', type: 'Commercial', cameras: 156, health: 74, status: 'Warning', mrr: '$1,560' },
  { id: '4', name: 'Nexus Data Center', type: 'Enterprise', cameras: 300, health: 100, status: 'Active', mrr: '$3,000' },
  { id: '5', name: 'Apex Manufacturing', type: 'Industrial', cameras: 64, health: 45, status: 'Critical', mrr: '$640' },
];

const MOCK_REVENUE_INSIGHTS = [
  { insight: "Metro Health scaling edge nodes (+15%). Upsell opportunity: Fall Detection models.", priority: "High" },
  { insight: "Stellar Logistics using old firmware. High churn risk.", priority: "Critical" },
  { insight: "Pioneer Retail reaching camera cap limits. Pre-approve 50+ tier upgrade.", priority: "Medium" }
];

export function CRM() {
  const [searchTerm, setSearchTerm] = useState('');
  const [filterType, setFilterType] = useState('All');
  
  const filteredCustomers = MOCK_CUSTOMERS.filter(c => 
    (filterType === 'All' || c.type === filterType) &&
    c.name.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="crm-portal">
      {/* Header Insights */}
      <h2 style={{ fontSize: '18px', fontWeight: 600, margin: '0 0 20px', display: 'flex', alignItems: 'center', gap: '10px' }}>
        <i style={{ color: 'var(--vg)', fontStyle: 'normal' }}>⬡</i> Customer Intelligence Center
      </h2>

      <div className="grid-4" style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '20px', marginBottom: '24px' }}>
        <div className="eg-panel crm-kpi">
          <div className="eg-panel-body" style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
            <div className="k-icon" style={{ width: '40px', height: '40px', borderRadius: '10px', background: 'rgba(34, 211, 238, .1)', color: 'var(--cyan)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Users size={20} />
            </div>
            <div className="k-data">
              <span style={{ fontSize: '11px', color: 'var(--t2)', textTransform: 'uppercase' }}>Active Organizations</span>
              <div style={{ fontSize: '24px', fontWeight: 600 }}>142</div>
            </div>
          </div>
        </div>

        <div className="eg-panel crm-kpi">
          <div className="eg-panel-body" style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
            <div className="k-icon" style={{ width: '40px', height: '40px', borderRadius: '10px', background: 'rgba(146, 77, 191, .1)', color: 'var(--vg)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <CreditCard size={20} />
            </div>
            <div className="k-data">
              <span style={{ fontSize: '11px', color: 'var(--t2)', textTransform: 'uppercase' }}>Total MRR</span>
              <div style={{ fontSize: '24px', fontWeight: 600 }}>$124.5k <span style={{ fontSize: '12px', color: 'var(--green)', marginLeft: '6px' }}>↑ 12%</span></div>
            </div>
          </div>
        </div>

        <div className="eg-panel crm-kpi">
          <div className="eg-panel-body" style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
            <div className="k-icon" style={{ width: '40px', height: '40px', borderRadius: '10px', background: 'rgba(255, 77, 141, .1)', color: 'var(--mag)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Activity size={20} />
            </div>
            <div className="k-data">
               <span style={{ fontSize: '11px', color: 'var(--t2)', textTransform: 'uppercase' }}>Avg System Health</span>
               <div style={{ fontSize: '24px', fontWeight: 600 }}>96.4%</div>
            </div>
          </div>
        </div>
        
        <div className="eg-panel crm-kpi">
          <div className="eg-panel-body" style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
            <div className="k-icon" style={{ width: '40px', height: '40px', borderRadius: '10px', background: 'rgba(251, 191, 36, .1)', color: 'var(--yellow)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <BellRing size={20} />
            </div>
            <div className="k-data">
               <span style={{ fontSize: '11px', color: 'var(--t2)', textTransform: 'uppercase' }}>Churn Risks</span>
               <div style={{ fontSize: '24px', fontWeight: 600 }}>3</div>
            </div>
          </div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 300px', gap: '24px' }}>
        {/* Customer Roster */}
        <div className="eg-panel">
          <div className="eg-panel-hdr" style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
            <h3>Customer Intelligence Database</h3>
            <div style={{ display: 'flex', gap: '10px' }}>
              <select className="eg-input" style={{ background: 'rgba(0,0,0,0.3)', color: 'var(--t1)', border: '1px solid rgba(255,255,255,0.1)', padding: '5px 10px', borderRadius: '6px', fontSize: '12px' }} value={filterType} onChange={e => setFilterType(e.target.value)}>
                <option value="All">All Types</option>
                <option value="Enterprise">Enterprise</option>
                <option value="Industrial">Industrial</option>
                <option value="Commercial">Commercial</option>
              </select>
              <div style={{ position: 'relative' }}>
                <Search size={14} style={{ position: 'absolute', left: '8px', top: '50%', transform: 'translateY(-50%)', color: 'var(--t2)' }} />
                <input type="text" placeholder="Search accounts..." style={{ background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.1)', color: '#fff', padding: '5px 10px 5px 28px', borderRadius: '6px', fontSize: '12px' }} value={searchTerm} onChange={e => setSearchTerm(e.target.value)} />
              </div>
            </div>
          </div>
          <div className="eg-panel-body" style={{ padding: 0 }}>
            {/* Table */}
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
              <thead>
                <tr style={{ background: 'rgba(255,255,255,0.02)', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                  <th style={{ padding: '12px 20px', fontSize: '11px', color: 'var(--t2)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Organization</th>
                  <th style={{ padding: '12px 20px', fontSize: '11px', color: 'var(--t2)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Cameras</th>
                  <th style={{ padding: '12px 20px', fontSize: '11px', color: 'var(--t2)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Health</th>
                  <th style={{ padding: '12px 20px', fontSize: '11px', color: 'var(--t2)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>MRR</th>
                  <th style={{ padding: '12px 20px', fontSize: '11px', color: 'var(--t2)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Status</th>
                  <th style={{ padding: '12px 20px', fontSize: '11px', color: 'var(--t2)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {filteredCustomers.map(c => (
                  <tr key={c.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.02)', transition: 'background 0.2s', cursor: 'pointer' }} className="hover:bg-white/5">
                    <td style={{ padding: '14px 20px' }}>
                      <div style={{ display: 'flex', flexDirection: 'column' }}>
                        <span style={{ fontSize: '13px', fontWeight: 500, color: '#fff' }}>{c.name}</span>
                        <span style={{ fontSize: '11px', color: 'var(--t2)' }}>{c.type}</span>
                      </div>
                    </td>
                    <td style={{ padding: '14px 20px', fontSize: '13px', color: 'var(--t1)' }}>{c.cameras} Nodes</td>
                    <td style={{ padding: '14px 20px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontSize: '13px', color: c.health > 90 ? 'var(--green)' : c.health > 70 ? 'var(--yellow)' : 'var(--mag)' }}>{c.health}%</span>
                        <div style={{ flex: 1, minWidth: '60px', height: '4px', background: 'rgba(255,255,255,0.1)', borderRadius: '2px' }}>
                          <div style={{ height: '100%', width: `${c.health}%`, background: c.health > 90 ? 'var(--green)' : c.health > 70 ? 'var(--yellow)' : 'var(--mag)', borderRadius: '2px' }}></div>
                        </div>
                      </div>
                    </td>
                    <td style={{ padding: '14px 20px', fontSize: '13px', fontWeight: 500, color: '#fff' }}>{c.mrr}</td>
                    <td style={{ padding: '14px 20px' }}>
                      <span className={`eg-pill ${c.status === 'Active' ? 'live' : c.status === 'Warning' ? 'warn' : 'alert'}`}>
                        {c.status}
                      </span>
                    </td>
                    <td style={{ padding: '14px 20px' }}>
                       <button style={{ background: 'transparent', border: '1px solid rgba(255,255,255,0.1)', color: 'var(--t1)', borderRadius: '6px', padding: '4px 10px', fontSize: '11px', cursor: 'pointer' }} className="hover:border-violet-500 hover:text-violet-400 transition-colors">Manage</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* AI Insights Panel */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div className="eg-panel" style={{ flex: 1, background: 'linear-gradient(180deg, rgba(255,255,255,0.06) 0%, rgba(255,255,255,0.02) 100%)' }}>
            <div className="eg-panel-hdr" style={{ borderBottom: 'none', paddingBottom: 0 }}>
              <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--vg)' }}>
                <Zap size={14} /> AI Revenue Insights
              </h3>
            </div>
            <div className="eg-panel-body" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {MOCK_REVENUE_INSIGHTS.map((insight, idx) => (
                <div key={idx} style={{ padding: '12px', background: 'rgba(0,0,0,0.4)', borderRadius: '10px', borderLeft: `3px solid ${insight.priority === 'Critical' ? 'var(--mag)' : insight.priority === 'High' ? 'var(--vg)' : 'var(--cyan)'}` }}>
                  <p style={{ margin: 0, fontSize: '12px', color: 'var(--t1)', lineHeight: '1.5' }}>{insight.insight}</p>
                  <div style={{ marginTop: '8px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '10px', color: 'var(--t2)', textTransform: 'uppercase' }}>Recommended Action</span>
                    <ArrowUpRight size={14} style={{ color: 'var(--vg)', cursor: 'pointer' }} />
                  </div>
                </div>
              ))}
            </div>
          </div>
          
          <button className="eg-btn primary" style={{ width: '100%', padding: '14px', fontSize: '14px', display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '8px' }}>
            <Cpu size={16} /> Generate Monthly Forecast
          </button>
        </div>

      </div>

    </div>
  );
}
