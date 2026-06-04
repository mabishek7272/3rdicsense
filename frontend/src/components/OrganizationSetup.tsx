import { useState } from 'react';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Badge } from './ui/badge';
import { 
  Building, 
  Home, 
  Users, 
  MapPin, 
  Phone, 
  Globe,
  ArrowRight,
  Check,
  Zap,
  Shield,
  Activity
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

// --- Shared Glass Panel ---
const GlassPanel: React.FC<{ children: React.ReactNode; className?: string; title?: string; icon?: any; description?: string }> = ({ children, className = '', title, icon: Icon, description }) => (
  <div className={`bg-white/5 backdrop-blur-3xl border border-white/10 rounded-3xl overflow-hidden shadow-[0_0_50px_rgba(0,0,0,0.5)] ${className}`}>
    {(title || Icon || description) && (
      <div className="px-8 py-6 border-b border-white/5 bg-white/[0.02]">
        <div className="flex items-center gap-4 mb-2">
          {Icon && <div className="w-10 h-10 rounded-xl bg-blue-500/10 flex items-center justify-center border border-blue-500/20"><Icon className="w-5 h-5 text-blue-400" /></div>}
          {title && <h3 className="text-sm font-black tracking-[0.2em] text-white uppercase">{title}</h3>}
        </div>
        {description && <p className="text-[10px] text-blue-100/40 font-light tracking-widest italic uppercase mt-2">{description}</p>}
      </div>
    )}
    <div className="p-8">
      {children}
    </div>
  </div>
);

interface OrganizationSetupProps {
  userData: any;
  onComplete: (setupData: any) => void;
}

export function OrganizationSetup({ userData, onComplete }: OrganizationSetupProps) {
  const [selectedType, setSelectedType] = useState<'organization' | 'household' | null>(null);
  const [orgData, setOrgData] = useState({
    name: '',
    type: '',
    address: '',
    phone: '',
    website: '',
    employeeCount: ''
  });
  const [householdData, setHouseholdData] = useState({
    houseName: '',
    address: '',
    members: '',
    propertyType: ''
  });

  const handleComplete = () => {
    const setupData = {
      type: selectedType,
      ...(selectedType === 'organization' ? { 
        organization: {
          name: orgData.name,
          type: orgData.type,
          address: orgData.address,
          phone: orgData.phone,
          website: orgData.website,
          employeeCount: orgData.employeeCount
        }
      } : { 
        household: {
          houseName: householdData.houseName,
          address: householdData.address,
          members: householdData.members,
          propertyType: householdData.propertyType
        }
      }),
      user: userData
    };
    onComplete(setupData);
  };

  const isFormValid = () => {
    if (!selectedType) return false;
    
    if (selectedType === 'organization') {
      return orgData.name && orgData.type && orgData.address;
    } else {
      return householdData.address && householdData.members;
    }
  };

  return (
    <div className="min-h-screen bg-[#0a0b14] flex flex-col items-center justify-center p-6 relative overflow-hidden text-white">
      {/* Neural Background */}
      <div className="fixed inset-0 pointer-events-none z-0">
        <div className="absolute top-1/4 right-1/4 w-[600px] h-[600px] bg-blue-600/5 blur-[120px] rounded-full" />
        <div className="absolute bottom-1/4 left-1/4 w-[400px] h-[400px] bg-purple-600/5 blur-[100px] rounded-full" />
        <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-[0.03] mix-blend-overlay" />
      </div>

      <div className="w-full max-w-4xl relative z-10">
        <div className="text-center mb-12">
          <motion.div initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="inline-flex items-center justify-center w-20 h-20 rounded-3xl bg-blue-600/10 border border-blue-500/20 mb-8 shadow-[0_0_30px_rgba(37,99,235,0.2)]">
             <Activity className="w-10 h-10 text-blue-400" />
          </motion.div>
          <h1 className="text-4xl md:text-5xl font-black tracking-tighter uppercase mb-4">Initialize Central Hub</h1>
          <p className="text-sm font-bold text-blue-100/40 uppercase tracking-[0.2em]">Select primary deployment architecture</p>
        </div>

        <GlassPanel>
          <div className="space-y-8">
            {/* Selection Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div 
                className={`cursor-pointer transition-all duration-300 rounded-3xl border-2 overflow-hidden relative group ${
                  selectedType === 'organization' ? 'border-blue-500 shadow-[0_0_40px_rgba(37,99,235,0.2)]' : 'border-white/5 hover:border-white/20'
                }`}
                onClick={() => setSelectedType('organization')}
              >
                <div className={`absolute inset-0 transition-opacity duration-300 ${selectedType === 'organization' ? 'bg-blue-600/10' : 'bg-black/40 group-hover:bg-white/5'}`} />
                <div className="p-8 relative z-10 text-center">
                  <div className={`w-16 h-16 mx-auto rounded-2xl flex items-center justify-center mb-6 transition-colors ${selectedType === 'organization' ? 'bg-blue-500' : 'bg-white/10 group-hover:bg-white/20'}`}>
                    <Building className={`w-8 h-8 ${selectedType === 'organization' ? 'text-white' : 'text-blue-100/60'}`} />
                  </div>
                  <h3 className="text-xl font-black uppercase tracking-tight mb-2">Enterprise Matrix</h3>
                  <p className="text-[10px] uppercase font-bold text-blue-100/40 tracking-widest leading-relaxed mb-6">
                    Commercial scale cognitive deployment
                  </p>
                  <div className="flex flex-wrap justify-center gap-2">
                    <Badge variant="outline" className={`text-[9px] font-black uppercase tracking-widest px-3 py-1 border-white/10 ${selectedType === 'organization' ? 'bg-blue-500/20 text-blue-400 border-blue-500/30' : 'text-blue-100/40'}`}>Global Sync</Badge>
                    <Badge variant="outline" className={`text-[9px] font-black uppercase tracking-widest px-3 py-1 border-white/10 ${selectedType === 'organization' ? 'bg-blue-500/20 text-blue-400 border-blue-500/30' : 'text-blue-100/40'}`}>High Density</Badge>
                  </div>
                </div>
                {selectedType === 'organization' && (
                  <div className="absolute top-4 right-4 text-blue-400 animate-pulse"><Check className="w-6 h-6" /></div>
                )}
              </div>

              <div 
                className={`cursor-pointer transition-all duration-300 rounded-3xl border-2 overflow-hidden relative group ${
                  selectedType === 'household' ? 'border-emerald-500 shadow-[0_0_40px_rgba(16,185,129,0.2)]' : 'border-white/5 hover:border-white/20'
                }`}
                onClick={() => setSelectedType('household')}
              >
                <div className={`absolute inset-0 transition-opacity duration-300 ${selectedType === 'household' ? 'bg-emerald-600/10' : 'bg-black/40 group-hover:bg-white/5'}`} />
                <div className="p-8 relative z-10 text-center">
                  <div className={`w-16 h-16 mx-auto rounded-2xl flex items-center justify-center mb-6 transition-colors ${selectedType === 'household' ? 'bg-emerald-500' : 'bg-white/10 group-hover:bg-white/20'}`}>
                    <Home className={`w-8 h-8 ${selectedType === 'household' ? 'text-white' : 'text-blue-100/60'}`} />
                  </div>
                  <h3 className="text-xl font-black uppercase tracking-tight mb-2">Residential Node</h3>
                  <p className="text-[10px] uppercase font-bold text-blue-100/40 tracking-widest leading-relaxed mb-6">
                    Personal perimeter security architecture
                  </p>
                  <div className="flex flex-wrap justify-center gap-2">
                    <Badge variant="outline" className={`text-[9px] font-black uppercase tracking-widest px-3 py-1 border-white/10 ${selectedType === 'household' ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' : 'text-blue-100/40'}`}>Local Triage</Badge>
                    <Badge variant="outline" className={`text-[9px] font-black uppercase tracking-widest px-3 py-1 border-white/10 ${selectedType === 'household' ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' : 'text-blue-100/40'}`}>Auto-Guard</Badge>
                  </div>
                </div>
                {selectedType === 'household' && (
                  <div className="absolute top-4 right-4 text-emerald-400 animate-pulse"><Check className="w-6 h-6" /></div>
                )}
              </div>
            </div>

            <AnimatePresence mode="wait">
              {selectedType === 'organization' && (
                <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }}>
                  <div className="pt-8 border-t border-white/5 space-y-6">
                    <h4 className="text-[10px] font-black text-blue-400 uppercase tracking-[0.2em] flex items-center gap-2 mb-6">
                       <Zap className="w-4 h-4" /> Enterprise Registration Parameters
                    </h4>
                    
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div className="space-y-2">
                        <Label htmlFor="org-name" className="text-[10px] font-black uppercase tracking-widest text-blue-100/60">Entity Designation (Required)</Label>
                        <Input
                          id="org-name"
                          placeholder="e.g. Apex Dynamics"
                          value={orgData.name}
                          onChange={(e) => setOrgData({...orgData, name: e.target.value})}
                          className="bg-black/40 border-white/10 text-white placeholder:text-white/20 py-6 px-4 rounded-2xl"
                        />
                      </div>
                      <div className="space-y-2">
                        <Label htmlFor="org-type" className="text-[10px] font-black uppercase tracking-widest text-blue-100/60">Industry Classification (Required)</Label>
                        <Input
                          id="org-type"
                          placeholder="e.g. Aeronautics / Logistics"
                          value={orgData.type}
                          onChange={(e) => setOrgData({...orgData, type: e.target.value})}
                          className="bg-black/40 border-white/10 text-white placeholder:text-white/20 py-6 px-4 rounded-2xl"
                        />
                      </div>
                    </div>
                    
                    <div className="space-y-2">
                      <Label htmlFor="org-address" className="text-[10px] font-black uppercase tracking-widest text-blue-100/60">HQ Coordinates (Required)</Label>
                      <div className="relative">
                        <MapPin className="absolute left-4 top-1/2 transform -translate-y-1/2 h-5 w-5 text-blue-100/20" />
                        <Input
                          id="org-address"
                          placeholder="Global physical location"
                          value={orgData.address}
                          onChange={(e) => setOrgData({...orgData, address: e.target.value})}
                          className="bg-black/40 border-white/10 text-white placeholder:text-white/20 py-6 pl-14 pr-4 rounded-2xl"
                        />
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                      <div className="space-y-2">
                        <Label htmlFor="org-phone" className="text-[10px] font-black uppercase tracking-widest text-blue-100/60">Comm Link</Label>
                        <div className="relative">
                          <Phone className="absolute left-4 top-1/2 transform -translate-y-1/2 h-4 w-4 text-blue-100/20" />
                          <Input
                            id="org-phone"
                            placeholder="+1 (555) 000-0000"
                            value={orgData.phone}
                            onChange={(e) => setOrgData({...orgData, phone: e.target.value})}
                            className="bg-black/40 border-white/10 text-white placeholder:text-white/20 py-6 pl-12 pr-4 rounded-2xl"
                          />
                        </div>
                      </div>
                      <div className="space-y-2">
                        <Label htmlFor="org-website" className="text-[10px] font-black uppercase tracking-widest text-blue-100/60">Public Interface</Label>
                        <div className="relative">
                          <Globe className="absolute left-4 top-1/2 transform -translate-y-1/2 h-4 w-4 text-blue-100/20" />
                          <Input
                            id="org-website"
                            placeholder="domain.net"
                            value={orgData.website}
                            onChange={(e) => setOrgData({...orgData, website: e.target.value})}
                            className="bg-black/40 border-white/10 text-white placeholder:text-white/20 py-6 pl-12 pr-4 rounded-2xl"
                          />
                        </div>
                      </div>
                      <div className="space-y-2">
                        <Label htmlFor="employee-count" className="text-[10px] font-black uppercase tracking-widest text-blue-100/60">Scale</Label>
                        <div className="relative">
                          <Users className="absolute left-4 top-1/2 transform -translate-y-1/2 h-4 w-4 text-blue-100/20" />
                          <Input
                            id="employee-count"
                            placeholder="e.g. 1000+"
                            value={orgData.employeeCount}
                            onChange={(e) => setOrgData({...orgData, employeeCount: e.target.value})}
                            className="bg-black/40 border-white/10 text-white placeholder:text-white/20 py-6 pl-12 pr-4 rounded-2xl"
                          />
                        </div>
                      </div>
                    </div>
                  </div>
                </motion.div>
              )}

              {selectedType === 'household' && (
                <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }}>
                  <div className="pt-8 border-t border-white/5 space-y-6">
                    <h4 className="text-[10px] font-black text-emerald-400 uppercase tracking-[0.2em] flex items-center gap-2 mb-6">
                       <Shield className="w-4 h-4" /> Residential Authorization Parameters
                    </h4>

                    <div className="space-y-2">
                      <Label htmlFor="house-name" className="text-[10px] font-black uppercase tracking-widest text-blue-100/60">Sector Alias (Optional)</Label>
                      <Input
                        id="house-name"
                        placeholder="e.g. Gamma Safehouse"
                        value={householdData.houseName}
                        onChange={(e) => setHouseholdData({...householdData, houseName: e.target.value})}
                        className="bg-black/40 border-white/10 text-white placeholder:text-white/20 py-6 px-4 rounded-2xl"
                      />
                    </div>
                    
                    <div className="space-y-2">
                      <Label htmlFor="house-address" className="text-[10px] font-black uppercase tracking-widest text-blue-100/60">Physical Coordinates (Required)</Label>
                      <div className="relative">
                        <MapPin className="absolute left-4 top-1/2 transform -translate-y-1/2 h-5 w-5 text-blue-100/20" />
                        <Input
                          id="house-address"
                          placeholder="Primary address for emergency dispatch"
                          value={householdData.address}
                          onChange={(e) => setHouseholdData({...householdData, address: e.target.value})}
                          className="bg-black/40 border-white/10 text-white placeholder:text-white/20 py-6 pl-14 pr-4 rounded-2xl"
                        />
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div className="space-y-2">
                        <Label htmlFor="family-members" className="text-[10px] font-black uppercase tracking-widest text-blue-100/60">Authorized Personnel (Required)</Label>
                        <div className="relative">
                          <Users className="absolute left-4 top-1/2 transform -translate-y-1/2 h-4 w-4 text-blue-100/20" />
                          <Input
                            id="family-members"
                            type="number"
                            placeholder="e.g. 4"
                            value={householdData.members}
                            onChange={(e) => setHouseholdData({...householdData, members: e.target.value})}
                            className="bg-black/40 border-white/10 text-white placeholder:text-white/20 py-6 pl-12 pr-4 rounded-2xl"
                          />
                        </div>
                      </div>
                      <div className="space-y-2">
                        <Label htmlFor="property-type" className="text-[10px] font-black uppercase tracking-widest text-blue-100/60">Structure Type</Label>
                        <Input
                          id="property-type"
                          placeholder="e.g. Single Family / Complex"
                          value={householdData.propertyType}
                          onChange={(e) => setHouseholdData({...householdData, propertyType: e.target.value})}
                          className="bg-black/40 border-white/10 text-white placeholder:text-white/20 py-6 px-4 rounded-2xl"
                        />
                      </div>
                    </div>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Completion Trigger */}
            <AnimatePresence>
              {selectedType && (
                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mt-8 pt-8 border-t border-white/5 flex justify-end">
                  <Button 
                    onClick={handleComplete}
                    disabled={!isFormValid()}
                    className={`font-black text-[10px] uppercase tracking-widest px-10 py-6 rounded-2xl transition-all ${
                       isFormValid() 
                         ? `shadow-[0_0_30px_rgba(${selectedType === 'organization' ? '37,99,235' : '16,185,129'},0.3)] ${selectedType === 'organization' ? 'bg-blue-600 hover:bg-blue-500' : 'bg-emerald-600 hover:bg-emerald-500'} text-white`
                         : 'bg-white/5 border border-white/10 text-white/20 cursor-not-allowed'
                    }`}
                  >
                    Establish Node Genesis
                    <ArrowRight className="h-5 w-5 ml-3" />
                  </Button>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </GlassPanel>
      </div>
    </div>
  );
}