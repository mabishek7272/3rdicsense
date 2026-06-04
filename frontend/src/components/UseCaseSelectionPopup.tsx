import { useState } from 'react';
import './UseCaseAnimations.css';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Label } from './ui/label';
import { Checkbox } from './ui/checkbox';
import {
    Shield,
    Car,
    Flame,
    Eye,
    Camera,
    ArrowRight,
    X,
    UserX,
    Clock,
    AlertTriangle
} from 'lucide-react';

// Detection use cases with animations
const DETECTION_USE_CASES = [
    {
        id: 'intrusion',
        name: 'Intrusion Detection',
        description: 'Detect unauthorized entry and trespassing',
        icon: 'Shield',
        animation: {
            type: 'intrusion',
            preview: 'Motion detection with person tracking'
        }
    },
    {
        id: 'loitering',
        name: 'Loitering Detection',
        description: 'Identify people staying in areas for extended periods',
        icon: 'Eye',
        animation: {
            type: 'loitering',
            preview: 'Time-based presence monitoring'
        }
    },
    {
        id: 'fire',
        name: 'Fire & Smoke Detection',
        description: 'Early detection of fire and smoke hazards',
        icon: 'Flame',
        animation: {
            type: 'fire',
            preview: 'Real-time flame and smoke recognition'
        }
    },
    {
        id: 'anpr',
        name: 'License Plate Recognition',
        description: 'Automatic number plate recognition for vehicles',
        icon: 'Car',
        animation: {
            type: 'anpr',
            preview: 'OCR-based license plate scanning'
        }
    },
    {
        id: 'fall',
        name: 'Fall Detection',
        description: 'Detect falls and emergency situations',
        icon: 'Shield',
        animation: {
            type: 'fall',
            preview: 'Pose estimation for fall detection'
        }
    },
    {
        id: 'suspicious',
        name: 'Suspicious Activity',
        description: 'Identify unusual behavior patterns',
        icon: 'Eye',
        animation: {
            type: 'suspicious',
            preview: 'AI-powered anomaly detection'
        }
    },
    {
        id: 'restricted_area',
        name: 'Restricted Area Violation',
        description: 'Detect unauthorized access to restricted zones',
        icon: 'Shield',
        animation: {
            type: 'restricted_area',
            preview: 'Zone-based access control monitoring'
        }
    },
    {
        id: 'no-security',
        name: 'No Security Detection',
        description: 'Monitor areas with no security personnel',
        icon: 'Eye',
        animation: {
            type: 'no-security',
            preview: 'Unmanned area surveillance'
        }
    },
    {
        id: 'theft-detection',
        name: 'Theft Detection',
        description: 'Detect potential theft by tracking people near vehicles',
        icon: 'AlertTriangle',
        animation: {
            type: 'theft',
            preview: 'Person-vehicle proximity monitoring'
        }
    },
    {
        id: 'enhanced-loitering',
        name: 'Enhanced Loitering Detection',
        description: 'Advanced detection of people staying in areas too long',
        icon: 'Clock',
        animation: {
            type: 'enhanced-loitering',
            preview: 'Improved stationary person tracking'
        }
    },
    {
        id: 'intrusion-detection',
        name: 'After-Hours Intrusion Detection',
        description: 'Detect unauthorized presence during restricted hours (21:00-06:00)',
        icon: 'UserX',
        animation: {
            type: 'after-hours-intrusion',
            preview: 'Night-time security monitoring'
        }
    }
];

interface UseCaseSelectionPopupProps {
    isOpen: boolean;
    onClose: () => void;
    onContinue: (selectedUseCases: string[]) => void;
    cameraIp: string;
}

export default function UseCaseSelectionPopup({
    isOpen,
    onClose,
    onContinue,
    cameraIp
}: UseCaseSelectionPopupProps) {
    const [selectedUseCases, setSelectedUseCases] = useState<string[]>([]);
    const [hoveredUseCase, setHoveredUseCase] = useState<string | null>(null);

    console.log('UseCaseSelectionPopup render - isOpen:', isOpen, 'cameraIp:', cameraIp);

    if (!isOpen) return null;

    const renderIcon = (iconName: string, className: string) => {
        switch (iconName) {
            case 'Shield': return <Shield className={className} />;
            case 'Car': return <Car className={className} />;
            case 'Flame': return <Flame className={className} />;
            case 'Eye': return <Eye className={className} />;
            case 'AlertTriangle': return <AlertTriangle className={className} />;
            case 'Clock': return <Clock className={className} />;
            case 'UserX': return <UserX className={className} />;
            default: return <Camera className={className} />;
        }
    };

    const AnimatedPreview = ({ useCase, isVisible }: { useCase: any, isVisible: boolean }) => {
        if (!isVisible) return null;

        const getAnimationElement = (type: string) => {
            switch (type) {
                case 'intrusion':
                    return (
                        <div className="relative">
                            <div className="w-40 h-28 bg-gradient-to-br from-gray-900 to-gray-800 rounded-lg border-2 border-gray-700 relative overflow-hidden shadow-2xl">
                                {/* Enhanced scanning sweep */}
                                <div className="absolute inset-0 bg-gradient-to-r from-transparent via-red-500/40 to-transparent animate-pulse" />

                                {/* Moving person figure */}
                                <div className="absolute bottom-2 left-3 transform transition-all duration-1000"
                                    style={{ animation: 'moveRight 4s linear infinite' }}>
                                    <div className="w-2 h-2 bg-red-500 rounded-full mb-1" />
                                    <div className="w-3 h-4 bg-red-600 rounded-sm relative">
                                        <div className="absolute top-1 -left-1 w-1.5 h-2 bg-red-600 rounded-sm" />
                                        <div className="absolute top-1 -right-1 w-1.5 h-2 bg-red-600 rounded-sm" />
                                    </div>
                                    <div className="flex justify-center gap-px mt-px">
                                        <div className="w-1 h-2 bg-red-600 rounded-sm animate-pulse" />
                                        <div className="w-1 h-2 bg-red-600 rounded-sm animate-pulse" />
                                    </div>
                                </div>

                                {/* Alert indicators */}
                                <div className="absolute top-1 right-1 text-sm text-red-300 animate-bounce font-bold">🚨</div>
                                <div className="absolute top-1 left-1 text-xs text-red-300 animate-pulse">BREACH</div>
                            </div>
                        </div>
                    );

                case 'loitering':
                    return (
                        <div className="relative">
                            <div className="w-40 h-28 bg-gradient-to-br from-gray-900 to-amber-900/20 rounded-lg border-2 border-gray-700 relative overflow-hidden shadow-2xl">
                                {/* Person standing still */}
                                <div className="absolute bottom-2 left-16 transform animate-pulse">
                                    <div className="w-2.5 h-2.5 bg-amber-400 rounded-full mb-1" />
                                    <div className="w-4 h-5 bg-amber-500 rounded-sm relative">
                                        <div className="absolute top-1 -left-1 w-1.5 h-2.5 bg-amber-600 rounded-sm" />
                                        <div className="absolute top-1 -right-1 w-1.5 h-2.5 bg-amber-600 rounded-sm" />
                                    </div>
                                    <div className="flex justify-center gap-px mt-px">
                                        <div className="w-1.5 h-3 bg-amber-600 rounded-sm" />
                                        <div className="w-1.5 h-3 bg-amber-600 rounded-sm" />
                                    </div>
                                </div>

                                {/* Time accumulation rings */}
                                <div className="absolute bottom-0 left-15 w-8 h-8 border-2 border-amber-400/70 rounded-full animate-ping" />
                                <div className="absolute bottom-0 left-14 w-10 h-10 border border-amber-300/50 rounded-full animate-ping" />

                                {/* Timer display */}
                                <div className="absolute top-1 right-1 text-sm text-amber-300 font-bold animate-pulse">8:17</div>
                                <div className="absolute top-1 left-1 text-xs text-amber-300 animate-pulse">LOITERING</div>
                            </div>
                        </div>
                    );

                case 'fire':
                    return (
                        <div className="relative">
                            <div className="w-40 h-28 bg-gradient-to-br from-gray-900 to-orange-900/30 rounded-lg border-2 border-gray-700 relative overflow-hidden shadow-2xl">
                                {/* Flame layers */}
                                <div className="absolute bottom-0 left-8 w-4 h-10 bg-gradient-to-t from-red-800 via-orange-500 to-yellow-400 rounded-full transform origin-bottom animate-pulse" />
                                <div className="absolute bottom-0 left-11 w-5 h-12 bg-gradient-to-t from-red-700 via-orange-400 to-yellow-300 rounded-full transform origin-bottom animate-pulse" />

                                {/* Smoke effect */}
                                <div className="absolute top-2 left-10 w-10 h-5 bg-gradient-to-r from-gray-700/80 via-gray-500/60 to-transparent rounded-full blur-sm animate-pulse" />

                                {/* Fire indicators */}
                                <div className="absolute top-1 right-1 text-sm text-red-300 animate-bounce font-bold">🔥</div>
                                <div className="absolute top-1 left-1 text-xs text-orange-300 animate-pulse">FIRE</div>
                            </div>
                        </div>
                    );

                case 'anpr':
                    return (
                        <div className="relative">
                            <div className="w-40 h-28 bg-gradient-to-br from-gray-900 to-green-900/20 rounded-lg border-2 border-gray-700 relative overflow-hidden shadow-2xl">
                                {/* Car */}
                                <div className="absolute bottom-6 left-4 w-16 h-6 bg-gradient-to-r from-gray-700 to-gray-600 rounded-sm shadow-lg">
                                    <div className="absolute -top-2 left-2 w-12 h-3 bg-gray-800 rounded-sm" />
                                    <div className="absolute -bottom-1 left-1 w-3 h-3 bg-gray-900 rounded-full" />
                                    <div className="absolute -bottom-1 right-1 w-3 h-3 bg-gray-900 rounded-full" />
                                </div>

                                {/* License plate */}
                                <div className="absolute bottom-2 left-7 w-12 h-6 bg-white rounded border-2 border-gray-400 flex items-center justify-center">
                                    <span className="text-sm text-black font-bold">XYZ-9876</span>
                                </div>

                                {/* Recognition box */}
                                <div className="absolute bottom-2 left-7 w-12 h-6 border-3 border-green-400 rounded animate-pulse" />

                                {/* Status */}
                                <div className="absolute top-1 left-1 text-xs text-green-400 animate-pulse font-bold">SCAN</div>
                                <div className="absolute top-1 right-1 text-xs text-green-400 animate-bounce font-bold">✓ OK</div>
                            </div>
                        </div>
                    );

                case 'fall':
                    return (
                        <div className="relative">
                            <div className="w-40 h-28 bg-gradient-to-br from-gray-900 to-red-900/25 rounded-lg border-2 border-gray-700 relative overflow-hidden shadow-2xl">
                                {/* Person falling */}
                                <div className="absolute bottom-2 left-10 transform rotate-90 animate-pulse">
                                    <div className="w-2.5 h-2.5 bg-red-500 rounded-full mb-1" />
                                    <div className="w-4 h-5 bg-red-600 rounded-sm relative">
                                        <div className="absolute top-1 -left-1 w-2 h-1 bg-red-600 rounded-sm transform rotate-45" />
                                        <div className="absolute top-1 -right-1 w-2 h-1 bg-red-600 rounded-sm transform -rotate-45" />
                                    </div>
                                    <div className="flex justify-center gap-px mt-px">
                                        <div className="w-1.5 h-3 bg-red-600 rounded-sm" />
                                        <div className="w-1.5 h-3 bg-red-600 rounded-sm" />
                                    </div>
                                </div>

                                {/* Impact zone */}
                                <div className="absolute bottom-1 left-8 w-10 h-3 bg-gradient-to-r from-red-500/70 via-red-400/50 to-red-300/30 rounded animate-ping" />

                                {/* Alert */}
                                <div className="absolute top-1 right-1 text-sm text-red-300 font-bold animate-pulse">99.8%</div>
                                <div className="absolute top-1 left-1 text-xs text-red-300 animate-pulse">FALL</div>
                            </div>
                        </div>
                    );

                case 'suspicious':
                    return (
                        <div className="relative">
                            <div className="w-40 h-28 bg-gradient-to-br from-gray-900 to-orange-900/20 rounded-lg border-2 border-gray-700 relative overflow-hidden shadow-2xl">
                                {/* Multiple people with erratic movement */}
                                <div className="absolute bottom-2 left-4 transform animate-pulse">
                                    <div className="w-2 h-2 bg-orange-500 rounded-full mb-1" />
                                    <div className="w-3 h-4 bg-orange-600 rounded-sm" />
                                </div>

                                <div className="absolute bottom-4 left-16 transform animate-pulse">
                                    <div className="w-2 h-2 bg-orange-400 rounded-full mb-1" />
                                    <div className="w-3 h-4 bg-orange-500 rounded-sm" />
                                </div>

                                {/* Chaotic path indicators */}
                                <div className="absolute bottom-10 left-5 w-14 h-0.5 bg-gradient-to-r from-orange-500 to-transparent transform rotate-12 animate-pulse" />
                                <div className="absolute bottom-8 left-3 w-12 h-0.5 bg-gradient-to-r from-orange-300 to-transparent transform rotate-45 animate-pulse" />

                                {/* Alert */}
                                <div className="absolute top-1 right-1 text-sm text-orange-300 font-bold animate-bounce">⚠️</div>
                                <div className="absolute top-1 left-1 text-xs text-orange-300 animate-pulse">ANOMALY</div>
                            </div>
                        </div>
                    );

                case 'restricted_area':
                    return (
                        <div className="relative">
                            <div className="w-40 h-28 bg-gradient-to-br from-gray-900 to-red-900/30 rounded-lg border-2 border-gray-700 relative overflow-hidden shadow-2xl">
                                {/* Enhanced scanning sweep */}
                                <div className="absolute inset-0 bg-gradient-to-r from-transparent via-red-500/30 to-transparent animate-pulse" />
                                
                                {/* Restricted zone boundary */}
                                <div className="absolute inset-2 border-2 border-red-500 border-dashed rounded animate-pulse" />
                                
                                {/* Person crossing boundary with movement */}
                                <div className="absolute bottom-2 left-8 transform transition-all duration-1000"
                                    style={{ animation: 'moveRight 3s linear infinite' }}>
                                    <div className="w-2.5 h-2.5 bg-red-500 rounded-full mb-1" />
                                    <div className="w-4 h-5 bg-red-600 rounded-sm relative">
                                        <div className="absolute top-1 -left-1 w-1.5 h-2.5 bg-red-600 rounded-sm" />
                                        <div className="absolute top-1 -right-1 w-1.5 h-2.5 bg-red-600 rounded-sm" />
                                    </div>
                                    <div className="flex justify-center gap-px mt-px">
                                        <div className="w-1 h-2 bg-red-600 rounded-sm animate-pulse" />
                                        <div className="w-1 h-2 bg-red-600 rounded-sm animate-pulse" />
                                    </div>
                                </div>

                                {/* Alert ripple effect */}
                                <div className="absolute bottom-0 left-7 w-8 h-8 border-2 border-red-400/70 rounded-full animate-ping" />
                                <div className="absolute bottom-0 left-6 w-10 h-10 border border-red-300/50 rounded-full animate-ping" />

                                {/* Enhanced warning indicators */}
                                <div className="absolute top-1 right-1 text-sm text-red-300 animate-bounce font-bold">🚨</div>
                                <div className="absolute top-1 left-1 text-xs text-red-300 animate-pulse font-bold">RESTRICTED</div>
                            </div>
                        </div>
                    );

                case 'no-security':
                    return (
                        <div className="relative">
                            <div className="w-40 h-28 bg-gradient-to-br from-gray-900 to-gray-700/20 rounded-lg border-2 border-gray-700 relative overflow-hidden shadow-2xl">
                                {/* Empty area with no security */}
                                <div className="absolute inset-4 border border-gray-500 border-dotted rounded" />
                                
                                {/* No security icon */}
                                <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2">
                                    <div className="w-8 h-8 border-2 border-gray-400 rounded-full relative animate-pulse">
                                        <div className="absolute inset-1 bg-gray-600 rounded-full" />
                                        <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-6 h-0.5 bg-red-500 rotate-45" />
                                    </div>
                                </div>

                                {/* Status indicators */}
                                <div className="absolute top-1 right-1 text-sm text-gray-400 animate-pulse font-bold">👤</div>
                                <div className="absolute top-1 left-1 text-xs text-gray-400 animate-pulse">NO SEC</div>
                            </div>
                        </div>
                    );

                case 'theft':
                    return (
                        <div className="relative">
                            <div className="w-40 h-28 bg-gradient-to-br from-gray-900 to-red-900/30 rounded-lg border-2 border-gray-700 relative overflow-hidden shadow-2xl">
                                {/* Vehicle */}
                                <div className="absolute bottom-4 left-4 w-12 h-5 bg-gradient-to-r from-gray-700 to-gray-600 rounded-sm shadow-lg">
                                    <div className="absolute -top-1 left-2 w-8 h-2 bg-gray-800 rounded-sm" />
                                    <div className="absolute -bottom-0.5 left-1 w-2 h-2 bg-gray-900 rounded-full" />
                                    <div className="absolute -bottom-0.5 right-1 w-2 h-2 bg-gray-900 rounded-full" />
                                </div>

                                {/* Person near vehicle */}
                                <div className="absolute bottom-2 left-20 transform animate-pulse">
                                    <div className="w-2 h-2 bg-red-500 rounded-full mb-1" />
                                    <div className="w-3 h-4 bg-red-600 rounded-sm relative">
                                        <div className="absolute top-1 -left-1 w-1.5 h-2 bg-red-600 rounded-sm" />
                                        <div className="absolute top-1 -right-1 w-1.5 h-2 bg-red-600 rounded-sm" />
                                    </div>
                                    <div className="flex justify-center gap-px mt-px">
                                        <div className="w-1 h-2 bg-red-600 rounded-sm" />
                                        <div className="w-1 h-2 bg-red-600 rounded-sm" />
                                    </div>
                                </div>

                                {/* Proximity alert */}
                                <div className="absolute bottom-0 left-16 w-8 h-8 border-2 border-red-400/70 rounded-full animate-ping" />
                                
                                {/* Alert indicators */}
                                <div className="absolute top-1 right-1 text-sm text-red-300 animate-bounce font-bold">⚠️</div>
                                <div className="absolute top-1 left-1 text-xs text-red-300 animate-pulse">THEFT</div>
                            </div>
                        </div>
                    );

                case 'enhanced-loitering':
                    return (
                        <div className="relative">
                            <div className="w-40 h-28 bg-gradient-to-br from-gray-900 to-yellow-900/20 rounded-lg border-2 border-gray-700 relative overflow-hidden shadow-2xl">
                                {/* Person standing still with enhanced tracking */}
                                <div className="absolute bottom-2 left-16 transform animate-pulse">
                                    <div className="w-2.5 h-2.5 bg-yellow-400 rounded-full mb-1" />
                                    <div className="w-4 h-5 bg-yellow-500 rounded-sm relative">
                                        <div className="absolute top-1 -left-1 w-1.5 h-2.5 bg-yellow-600 rounded-sm" />
                                        <div className="absolute top-1 -right-1 w-1.5 h-2.5 bg-yellow-600 rounded-sm" />
                                    </div>
                                    <div className="flex justify-center gap-px mt-px">
                                        <div className="w-1.5 h-3 bg-yellow-600 rounded-sm" />
                                        <div className="w-1.5 h-3 bg-yellow-600 rounded-sm" />
                                    </div>
                                </div>

                                {/* Enhanced tracking rings */}
                                <div className="absolute bottom-0 left-15 w-8 h-8 border-2 border-yellow-400/70 rounded-full animate-ping" />
                                <div className="absolute bottom-0 left-14 w-10 h-10 border border-yellow-300/50 rounded-full animate-ping" />
                                <div className="absolute bottom-0 left-13 w-12 h-12 border border-yellow-200/30 rounded-full animate-ping" />

                                {/* Enhanced timer display */}
                                <div className="absolute top-1 right-1 text-sm text-yellow-300 font-bold animate-pulse">2:15</div>
                                <div className="absolute top-1 left-1 text-xs text-yellow-300 animate-pulse">ENHANCED</div>
                            </div>
                        </div>
                    );

                case 'after-hours-intrusion':
                    return (
                        <div className="relative">
                            <div className="w-40 h-28 bg-gradient-to-br from-gray-900 to-purple-900/30 rounded-lg border-2 border-gray-700 relative overflow-hidden shadow-2xl">
                                {/* Night time indicator */}
                                <div className="absolute top-1 left-1 text-xs text-purple-300 animate-pulse">23:30</div>
                                <div className="absolute top-1 right-1 text-sm text-purple-300 animate-bounce font-bold">🌙</div>
                                
                                {/* Person intruding */}
                                <div className="absolute bottom-2 left-8 transform animate-pulse">
                                    <div className="w-2.5 h-2.5 bg-purple-400 rounded-full mb-1" />
                                    <div className="w-4 h-5 bg-purple-500 rounded-sm relative">
                                        <div className="absolute top-1 -left-1 w-1.5 h-2.5 bg-purple-600 rounded-sm" />
                                        <div className="absolute top-1 -right-1 w-1.5 h-2.5 bg-purple-600 rounded-sm" />
                                    </div>
                                    <div className="flex justify-center gap-px mt-px">
                                        <div className="w-1.5 h-3 bg-purple-600 rounded-sm" />
                                        <div className="w-1.5 h-3 bg-purple-600 rounded-sm" />
                                    </div>
                                </div>

                                {/* Night vision effect */}
                                <div className="absolute inset-0 bg-gradient-to-r from-transparent via-purple-500/20 to-transparent animate-pulse" />
                                
                                {/* Alert ripple */}
                                <div className="absolute bottom-0 left-6 w-10 h-10 border-2 border-purple-400/70 rounded-full animate-ping" />
                                
                                {/* Status */}
                                <div className="absolute bottom-1 left-1 text-xs text-purple-300 animate-pulse">INTRUSION</div>
                            </div>
                        </div>
                    );

                default:
                    return (
                        <div className="w-40 h-28 bg-gray-800 rounded-lg border border-gray-700 flex items-center justify-center">
                            <Camera className="h-12 w-12 text-gray-400 animate-pulse" />
                        </div>
                    );
            }
        };

        return (
            <div className="absolute top-full left-0 z-50 mt-2 p-3 bg-gray-900 border border-gray-700 rounded-lg shadow-xl pointer-events-none"
                style={{
                    transform: isVisible ? 'translateY(0) scale(1)' : 'translateY(-10px) scale(0.95)',
                    opacity: isVisible ? 1 : 0,
                    transition: 'all 0.2s ease-out'
                }}>
                <div className="space-y-2">
                    <div className="text-sm font-medium text-white">{useCase.name}</div>
                    {getAnimationElement(useCase.animation.type)}
                    <div className="text-xs text-gray-400 max-w-32">{useCase.animation.preview}</div>
                </div>
            </div>
        );
    };

    const handleContinue = () => {
        onContinue(selectedUseCases);
    };

    return (
        <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4">
            <div className="max-w-6xl w-full max-h-[90vh] overflow-y-auto">
                <Card className="bg-gray-900 border-gray-800">
                    <CardHeader className="flex flex-row items-center justify-between">
                        <div>
                            <CardTitle className="text-white flex items-center gap-2">
                                <Shield className="h-6 w-6" />
                                Select Detection Use Cases
                            </CardTitle>
                            <p className="text-gray-400 mt-1">
                                Camera IP: {cameraIp} - Choose what you want this camera to detect
                            </p>
                        </div>
                        <Button
                            variant="ghost"
                            size="icon"
                            onClick={onClose}
                            className="text-gray-400 hover:text-white"
                        >
                            <X className="h-6 w-6" />
                        </Button>
                    </CardHeader>

                    <CardContent className="space-y-6">
                        <div className="space-y-4">
                            {/* Select All Option */}
                            <div className="flex items-center space-x-3 p-3 bg-gray-800 rounded-lg border-2 border-blue-600">
                                <Checkbox
                                    id="select-all-cases"
                                    checked={selectedUseCases.length === DETECTION_USE_CASES.length}
                                    onCheckedChange={(checked) => {
                                        if (checked) {
                                            setSelectedUseCases(DETECTION_USE_CASES.map(uc => uc.id));
                                        } else {
                                            setSelectedUseCases([]);
                                        }
                                    }}
                                />
                                <div className="flex-1">
                                    <Label htmlFor="select-all-cases" className="text-white font-medium cursor-pointer">
                                        Select All Use Cases
                                    </Label>
                                    <p className="text-sm text-gray-400">Enable all available detection scenarios</p>
                                </div>
                            </div>

                            {/* Individual Use Cases */}
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                {DETECTION_USE_CASES.map((useCase) => (
                                    <div
                                        key={useCase.id}
                                        className={`relative flex items-center space-x-3 p-4 border-2 rounded-lg cursor-pointer transition-all duration-200 ${selectedUseCases.includes(useCase.id)
                                                ? 'border-blue-500 bg-blue-950'
                                                : 'border-gray-700 hover:border-gray-600 hover:bg-gray-800/50'
                                            }`}
                                        onClick={() => {
                                            if (selectedUseCases.includes(useCase.id)) {
                                                setSelectedUseCases(prev => prev.filter(id => id !== useCase.id));
                                            } else {
                                                setSelectedUseCases(prev => [...prev, useCase.id]);
                                            }
                                        }}
                                        onMouseEnter={() => setHoveredUseCase(useCase.id)}
                                        onMouseLeave={() => setHoveredUseCase(null)}
                                    >
                                        <Checkbox
                                            id={useCase.id}
                                            checked={selectedUseCases.includes(useCase.id)}
                                            onChange={() => { }} // Handled by parent div click
                                        />
                                        <div className="flex-1">
                                            <div className="flex items-center gap-2 mb-1">
                                                {renderIcon(useCase.icon, "h-4 w-4 text-blue-400")}
                                                <Label htmlFor={useCase.id} className="text-white font-medium cursor-pointer">
                                                    {useCase.name}
                                                </Label>
                                            </div>
                                            <p className="text-sm text-gray-400">{useCase.description}</p>
                                        </div>

                                        {/* Animated Preview Popup */}
                                        <AnimatedPreview
                                            useCase={useCase}
                                            isVisible={hoveredUseCase === useCase.id}
                                        />
                                    </div>
                                ))}
                            </div>

                            {selectedUseCases.length > 0 && (
                                <div className="bg-blue-900/20 border border-blue-600 rounded-lg p-3">
                                    <p className="text-blue-400 text-sm font-medium mb-1">
                                        Selected {selectedUseCases.length} use case{selectedUseCases.length > 1 ? 's' : ''}
                                    </p>
                                    <p className="text-blue-300 text-xs">
                                        These detection scenarios will be available for this camera.
                                    </p>
                                </div>
                            )}
                        </div>

                        <div className="flex gap-3 pt-4">
                            <Button
                                variant="outline"
                                onClick={onClose}
                                className="border-gray-700 text-gray-300"
                            >
                                Cancel
                            </Button>
                            <Button
                                onClick={handleContinue}
                                disabled={selectedUseCases.length === 0}
                                className="flex-1 bg-blue-600 hover:bg-blue-700"
                            >
                                Continue to Camera Setup
                                <ArrowRight className="ml-2 h-4 w-4" />
                            </Button>
                        </div>
                    </CardContent>
                </Card>
            </div>
        </div>
    );
}
