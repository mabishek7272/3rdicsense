import { useState, useEffect } from 'react';
import { Button } from './ui/button';
import { Popover, PopoverContent, PopoverTrigger } from './ui/popover';
import { Calendar } from './ui/calendar';
import { CalendarIcon, ExternalLink, Clock, MapPin, Users } from 'lucide-react';
import { Badge } from './ui/badge';

interface GoogleCalendarEvent {
    id: string;
    summary: string;
    start: {
        date?: string;
        dateTime?: string;
    };
    end: {
        date?: string;
        dateTime?: string;
    };
    location?: string;
    attendees?: Array<{ email: string; displayName?: string; responseStatus: string }>;
    description?: string;
    htmlLink: string;
}

interface GoogleCalendarDatePickerProps {
    selectedDate?: Date;
    onSelect: (date: Date) => void;
    className?: string;
}

export function GoogleCalendarDatePicker({ selectedDate, onSelect, className = "" }: GoogleCalendarDatePickerProps) {
    const [isGoogleSignedIn, setIsGoogleSignedIn] = useState(false);
    const [calendarEvents, setCalendarEvents] = useState<GoogleCalendarEvent[]>([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    // Initialize Google API - Disabled to prevent console errors
    useEffect(() => {
        // Google Calendar integration is disabled
        // Remove this comment and implement proper API keys to enable
        setError('Google Calendar integration is currently disabled');
    }, []);

    const signInToGoogle = async () => {
        try {
            setLoading(true);
            const authInstance = window.gapi.auth2.getAuthInstance();
            await authInstance.signIn();
            setError(null);
        } catch (error) {
            console.error('Google sign-in failed:', error);
            setError('Failed to sign in to Google Calendar');
        } finally {
            setLoading(false);
        }
    };

    const signOutFromGoogle = async () => {
        try {
            const authInstance = window.gapi.auth2.getAuthInstance();
            await authInstance.signOut();
            setCalendarEvents([]);
        } catch (error) {
            console.error('Google sign-out failed:', error);
        }
    };

    const fetchCalendarEvents = async (date: Date) => {
        if (!isGoogleSignedIn) return;

        try {
            setLoading(true);
            const startOfDay = new Date(date);
            startOfDay.setHours(0, 0, 0, 0);

            const endOfDay = new Date(date);
            endOfDay.setHours(23, 59, 59, 999);

            const response = await window.gapi.client.calendar.events.list({
                calendarId: 'primary',
                timeMin: startOfDay.toISOString(),
                timeMax: endOfDay.toISOString(),
                showDeleted: false,
                singleEvents: true,
                maxResults: 10,
                orderBy: 'startTime'
            });

            setCalendarEvents(response.result.items || []);
            setError(null);
        } catch (error) {
            console.error('Failed to fetch calendar events:', error);
            setError('Failed to fetch calendar events');
        } finally {
            setLoading(false);
        }
    };

    const handleDateSelect = (date: Date | undefined) => {
        if (date) {
            onSelect(date);
            if (isGoogleSignedIn) {
                fetchCalendarEvents(date);
            }
        }
    };

    const formatEventTime = (event: GoogleCalendarEvent) => {
        const start = event.start.dateTime || event.start.date;
        const end = event.end.dateTime || event.end.date;

        if (event.start.dateTime) {
            const startTime = new Date(start!).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            const endTime = new Date(end!).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            return `${startTime} - ${endTime}`;
        }
        return 'All day';
    };

    const getEventDates = () => {
        const dates = new Set<string>();
        calendarEvents.forEach(event => {
            const date = event.start.dateTime || event.start.date;
            if (date) {
                dates.add(new Date(date).toDateString());
            }
        });
        return Array.from(dates).map(dateStr => new Date(dateStr));
    };

    return (
        <div className={`relative ${className}`}>
            <Popover>
                <PopoverTrigger asChild>
                    <Button
                        variant="outline"
                        className="border-gray-700 text-gray-300 hover:bg-gray-800 w-full justify-start"
                    >
                        <CalendarIcon className="h-4 w-4 mr-2" />
                        <span>{selectedDate ? selectedDate.toLocaleDateString() : "Select Date"}</span>
                        {isGoogleSignedIn && (
                            <Badge variant="outline" className="ml-2 border-green-500 text-green-400">
                                Google Connected
                            </Badge>
                        )}
                    </Button>
                </PopoverTrigger>
                <PopoverContent className="w-auto p-0 bg-gray-900 border-gray-700 z-[9999]" align="start">
                    <div className="p-4 space-y-4">
                        {/* Google Calendar Integration */}
                        <div className="border-b border-gray-700 pb-4">
                            <div className="flex items-center justify-between mb-3">
                                <h4 className="text-sm font-medium text-white">Google Calendar</h4>
                                {isGoogleSignedIn ? (
                                    <Button
                                        onClick={signOutFromGoogle}
                                        variant="outline"
                                        size="sm"
                                        className="text-xs border-red-600 text-red-400 hover:bg-red-900"
                                    >
                                        Sign Out
                                    </Button>
                                ) : (
                                    <Button
                                        onClick={signInToGoogle}
                                        disabled={loading}
                                        variant="outline"
                                        size="sm"
                                        className="text-xs border-blue-600 text-blue-400 hover:bg-blue-900"
                                    >
                                        {loading ? 'Connecting...' : 'Connect'}
                                    </Button>
                                )}
                            </div>

                            {error && (
                                <div className="text-red-400 text-xs mb-2">{error}</div>
                            )}

                            <p className="text-gray-400 text-xs">
                                Google Calendar integration is currently disabled. Configure API keys to enable this feature.
                            </p>
                        </div>

                        {/* Calendar Component */}
                        <Calendar
                            mode="single"
                            selected={selectedDate}
                            onSelect={handleDateSelect}
                            className="text-white"
                            modifiers={{
                                hasEvents: isGoogleSignedIn ? getEventDates() : []
                            }}
                            modifiersClassNames={{
                                hasEvents: "bg-blue-900 text-blue-200 font-semibold"
                            }}
                            classNames={{
                                months: "flex flex-col sm:flex-row space-y-4 sm:space-x-4 sm:space-y-0",
                                month: "space-y-4",
                                caption: "flex justify-center pt-1 relative items-center text-white",
                                caption_label: "text-sm font-medium text-white",
                                nav: "space-x-1 flex items-center",
                                nav_button: "h-7 w-7 bg-transparent p-0 hover:bg-gray-700 text-white",
                                nav_button_previous: "absolute left-1",
                                nav_button_next: "absolute right-1",
                                table: "w-full border-collapse space-y-1",
                                head_row: "flex",
                                head_cell: "text-gray-400 rounded-md w-9 font-normal text-[0.8rem]",
                                row: "flex w-full mt-2",
                                cell: "text-center text-sm p-0 relative [&:has([aria-selected])]:bg-gray-700 first:[&:has([aria-selected])]:rounded-l-md last:[&:has([aria-selected])]:rounded-r-md focus-within:relative focus-within:z-20",
                                day: "h-9 w-9 p-0 font-normal text-white hover:bg-gray-700 aria-selected:opacity-100 rounded-md",
                                day_selected: "bg-blue-600 text-white hover:bg-blue-600 hover:text-white focus:bg-blue-600 focus:text-white",
                                day_today: "bg-gray-700 text-white",
                                day_outside: "text-gray-500 opacity-50",
                                day_disabled: "text-gray-500 opacity-50",
                                day_range_middle: "aria-selected:bg-gray-700 aria-selected:text-white",
                                day_hidden: "invisible",
                            }}
                        />

                        {/* Events for Selected Date */}
                        {isGoogleSignedIn && selectedDate && calendarEvents.length > 0 && (
                            <div className="border-t border-gray-700 pt-4">
                                <h5 className="text-sm font-medium text-white mb-3">
                                    Events on {selectedDate.toLocaleDateString()}
                                </h5>
                                <div className="space-y-2 max-h-40 overflow-y-auto">
                                    {calendarEvents.map((event) => (
                                        <div
                                            key={event.id}
                                            className="p-2 bg-gray-800 rounded-lg text-xs space-y-1"
                                        >
                                            <div className="flex items-start justify-between">
                                                <span className="text-white font-medium truncate flex-1">
                                                    {event.summary || 'Untitled Event'}
                                                </span>
                                                <a
                                                    href={event.htmlLink}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    className="text-blue-400 hover:text-blue-300 ml-2"
                                                >
                                                    <ExternalLink className="h-3 w-3" />
                                                </a>
                                            </div>

                                            <div className="flex items-center gap-2 text-gray-400">
                                                <Clock className="h-3 w-3" />
                                                <span>{formatEventTime(event)}</span>
                                            </div>

                                            {event.location && (
                                                <div className="flex items-center gap-2 text-gray-400">
                                                    <MapPin className="h-3 w-3" />
                                                    <span className="truncate">{event.location}</span>
                                                </div>
                                            )}

                                            {event.attendees && event.attendees.length > 0 && (
                                                <div className="flex items-center gap-2 text-gray-400">
                                                    <Users className="h-3 w-3" />
                                                    <span>{event.attendees.length} attendee{event.attendees.length > 1 ? 's' : ''}</span>
                                                </div>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}

                        {isGoogleSignedIn && selectedDate && calendarEvents.length === 0 && !loading && (
                            <div className="border-t border-gray-700 pt-4">
                                <p className="text-gray-400 text-xs text-center">
                                    No events found for {selectedDate.toLocaleDateString()}
                                </p>
                            </div>
                        )}
                    </div>
                </PopoverContent>
            </Popover>
        </div>
    );
}

// Extend the global window object to include gapi
declare global {
    interface Window {
        gapi: any;
    }
}
