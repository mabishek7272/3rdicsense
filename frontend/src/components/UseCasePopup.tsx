import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import {
    Shield,
    UserX,
    Flame,
    Car,
    Eye,
    X,
    CheckCircle,
    ArrowRight
} from 'lucide-react';

interface UseCasePopupProps {
    onComplete: (selectedUseCases: string[]) => void;
    onSkip?: () => void;
    isVisible: boolean;
}

const DETECTION_USE_CASES = [
    {
        id: 'fallDetection',
        name: 'Fall Detection',
        icon: 'UserX',
        description: 'Detect when a person falls and needs assistance',
        benefits: ['Emergency response', 'Elderly care', 'Workplace safety']
    },
    {
        id: 'fireSmoke',
        name: 'Fire & Smoke Detection',
        icon: 'Flame',
        description: 'Early detection of fire and smoke hazards',
        benefits: ['Fire prevention', 'Property protection', 'Life safety']
    },
    {
        id: 'anpr',
        name: 'License Plate Recognition',
        icon: 'Car',
        description: 'Automatic number plate recognition for vehicles',
        benefits: ['Access control', 'Parking management', 'Security monitoring']
    },
    {
        id: 'motionDetection',
        name: 'Motion Detection',
        icon: 'Eye',
        description: 'Detect movement and unauthorized access',
        benefits: ['Intrusion detection', 'Perimeter security', 'Activity monitoring']
    }
];

export function UseCasePopup({ onComplete, onSkip, isVisible }: UseCasePopupProps) {
    const [selectedUseCases, setSelectedUseCases] = useState<string[]>([]);

    if (!isVisible) return null;

    const renderIcon = (iconName: string, className: string) => {
        switch (iconName) {
            case 'UserX':
                return <UserX className={className} />;
            case 'Flame':
                return <Flame className={className} />;
            case 'Car':
                return <Car className={className} />;
            case 'Eye':
                return <Eye className={className} />;
            default:
                return <Shield className={className} />;
        }
    };

    const handleToggleUseCase = (useCaseId: string) => {
        setSelectedUseCases(prev => {
            if (prev.includes(useCaseId)) {
                return prev.filter(id => id !== useCaseId);
            } else {
                return [...prev, useCaseId];
            }
        });
    };

    const handleSelectAll = () => {
        if (selectedUseCases.length === DETECTION_USE_CASES.length) {
            setSelectedUseCases([]);
        } else {
            setSelectedUseCases(DETECTION_USE_CASES.map(uc => uc.id));
        }
    };

    const handleComplete = () => {
        onComplete(selectedUseCases);
    };

    return (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <Card className="w-full max-w-4xl bg-gray-900 border-gray-800 max-h-[90vh] overflow-y-auto">
                <CardHeader className="relative">
                    <div className="flex items-center justify-between">
                        <div>
                            <CardTitle className="text-white flex items-center gap-2">
                                <Shield className="h-6 w-6 text-blue-500" />
                                Choose Your Detection Use Cases
                            </CardTitle>
                            <p className="text-gray-400 mt-2">
                                Select what you want your security system to detect and monitor
                            </p>
                        </div>
                        {onSkip && (
                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={onSkip}
                                className="text-gray-400 hover:text-white"
                            >
                                <X className="h-5 w-5" />
                            </Button>
                        )}
                    </div>
                </CardHeader>

                <CardContent className="space-y-6">
                    {/* Quick Actions */}
                    <div className="flex items-center justify-between">
                        <Button
                            variant="outline"
                            onClick={handleSelectAll}
                            className="border-blue-500/50 text-blue-400 hover:text-blue-300 hover:bg-blue-500/10"
                        >
                            {selectedUseCases.length === DETECTION_USE_CASES.length ? 'Deselect All' : 'Select All'}
                        </Button>

                        {selectedUseCases.length > 0 && (
                            <div className="flex items-center gap-2">
                                <Badge variant="outline" className="text-blue-400 border-blue-500">
                                    {selectedUseCases.length} selected
                                </Badge>
                            </div>
                        )}
                    </div>

                    {/* Use Cases Grid */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {DETECTION_USE_CASES.map((useCase) => (
                            <Card
                                key={useCase.id}
                                className={`cursor-pointer transition-all border-2 ${selectedUseCases.includes(useCase.id)
                                        ? 'border-blue-500 bg-blue-950/30'
                                        : 'border-gray-700 hover:border-gray-600 hover:bg-gray-800/50'
                                    }`}
                                onClick={() => handleToggleUseCase(useCase.id)}
                            >
                                <CardContent className="p-6 relative">
                                    {/* Selection indicator */}
                                    {selectedUseCases.includes(useCase.id) && (
                                        <div className="absolute top-4 right-4">
                                            <CheckCircle className="h-6 w-6 text-blue-400" />
                                        </div>
                                    )}

                                    {/* Use case content */}
                                    <div className="space-y-4">
                                        <div className="flex items-center gap-3">
                                            <div className={`p-3 rounded-lg ${selectedUseCases.includes(useCase.id)
                                                    ? 'bg-blue-500/20'
                                                    : 'bg-gray-700'
                                                }`}>
                                                {renderIcon(useCase.icon, `h-8 w-8 ${selectedUseCases.includes(useCase.id)
                                                        ? 'text-blue-400'
                                                        : 'text-gray-400'
                                                    }`)}
                                            </div>
                                            <div>
                                                <h3 className="text-white font-medium">{useCase.name}</h3>
                                            </div>
                                        </div>

                                        <p className="text-gray-400 text-sm">
                                            {useCase.description}
                                        </p>

                                        {/* Benefits */}
                                        <div>
                                            <p className="text-xs text-gray-500 mb-2">Key Benefits:</p>
                                            <div className="flex flex-wrap gap-1">
                                                {useCase.benefits.map((benefit, index) => (
                                                    <Badge
                                                        key={index}
                                                        variant="outline"
                                                        className={`text-xs ${selectedUseCases.includes(useCase.id)
                                                                ? 'border-blue-500/50 text-blue-400'
                                                                : 'border-gray-600 text-gray-500'
                                                            }`}
                                                    >
                                                        {benefit}
                                                    </Badge>
                                                ))}
                                            </div>
                                        </div>
                                    </div>
                                </CardContent>
                            </Card>
                        ))}
                    </div>

                    {/* Information Box */}
                    <div className="bg-blue-900/20 border border-blue-600 rounded-lg p-4">
                        <div className="flex items-start gap-3">
                            <Shield className="h-5 w-5 text-blue-400 mt-0.5" />
                            <div>
                                <p className="text-blue-400 text-sm font-medium mb-1">
                                    About Use Case Selection
                                </p>
                                <p className="text-blue-300 text-xs leading-relaxed">
                                    You can always modify these settings later in your dashboard.
                                    Select the detection types that best match your security needs.
                                    Each use case will be available for configuration on your cameras.
                                </p>
                            </div>
                        </div>
                    </div>

                    {/* Action Buttons */}
                    <div className="flex gap-3 pt-4">
                        {onSkip && (
                            <Button
                                variant="outline"
                                onClick={onSkip}
                                className="border-gray-700 text-gray-300"
                            >
                                Skip for Now
                            </Button>
                        )}

                        <Button
                            onClick={handleComplete}
                            disabled={selectedUseCases.length === 0}
                            className={`flex-1 ${selectedUseCases.length > 0
                                    ? 'bg-blue-600 hover:bg-blue-700'
                                    : 'bg-gray-600 cursor-not-allowed'
                                }`}
                        >
                            {selectedUseCases.length > 0 ? (
                                <>
                                    Continue with {selectedUseCases.length} Use Case{selectedUseCases.length > 1 ? 's' : ''}
                                    <ArrowRight className="ml-2 h-4 w-4" />
                                </>
                            ) : (
                                'Select at least one use case'
                            )}
                        </Button>
                    </div>
                </CardContent>
            </Card>
        </div>
    );
}
