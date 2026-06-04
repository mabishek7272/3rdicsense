import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Copy, Check, RefreshCw, Wifi, WifiOff, Clock, Terminal } from 'lucide-react';

export function AgentPairing({ onAddAlert }) {
  const [pairCode, setPairCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [expiresAt, setExpiresAt] = useState(null);
  const [timeRemaining, setTimeRemaining] = useState('');

  useEffect(() => {
    let interval;
    if (expiresAt) {
      // Initial calculation to verify the expiration time
      const now = new Date();
      const expires = new Date(expiresAt);
      const initialDiff = expires.getTime() - now.getTime();
      
      console.log('Timer setup:', {
        now: now.toISOString(),
        expires: expires.toISOString(),
        expiresAt: expiresAt,
        initialDiff: initialDiff,
        initialMinutes: Math.floor(initialDiff / 60000)
      });
      
      // Add 5 second buffer to prevent immediate expiration due to timing differences
      if (initialDiff <= 5000) {
        console.log('Code expired or expiring very soon, marking as expired');
        setTimeRemaining('Expired');
        return;
      }
      
      interval = setInterval(() => {
        const now = new Date();
        const expires = new Date(expiresAt);
        const diff = expires.getTime() - now.getTime();
        
        // Add 1 second buffer to prevent flickering
        if (diff <= 1000) {
          setTimeRemaining('Expired');
          clearInterval(interval);
        } else {
          const minutes = Math.floor(diff / 60000);
          const seconds = Math.floor((diff % 60000) / 1000);
          setTimeRemaining(`${minutes}:${seconds.toString().padStart(2, '0')}`);
        }
      }, 1000);
    }
    
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [expiresAt]);

  const generatePairCode = async () => {
    try {
      setLoading(true);
      const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://csense.airivu.in';
      const response = await fetch(`${API_BASE_URL}/api/agent/generate-pair-code`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('csense_auth_token')}`,
          'Content-Type': 'application/json'
        }
      });
      
      if (response.ok) {
        const data = await response.json();
        console.log('Pair code response:', data);
        setPairCode(data.pair_code);
        setExpiresAt(data.expires_at);
        
        // Log timing information for debugging
        const now = new Date();
        const expires = new Date(data.expires_at);
        const diff = expires.getTime() - now.getTime();
        console.log('Pair code timing:', {
          now: now.toISOString(),
          expires: expires.toISOString(),
          diff: diff,
          minutes: Math.floor(diff / 60000)
        });
        
        onAddAlert?.({
          type: 'success',
          title: 'Pair Code Generated',
          message: `Agent pair code ${data.pair_code} generated successfully. Valid for 10 minutes.`,
          source: 'Agent Pairing',
          priority: 'low'
        });
      } else {
        throw new Error('Failed to generate pair code');
      }
    } catch (error) {
      console.error('Failed to generate pair code:', error);
      onAddAlert?.({
        type: 'error',
        title: 'Pair Code Generation Failed',
        message: 'Failed to generate agent pair code. Please try again.',
        source: 'Agent Pairing',
        priority: 'medium'
      });
    } finally {
      setLoading(false);
    }
  };

  const copyPairCode = async () => {
    if (pairCode) {
      await navigator.clipboard.writeText(pairCode);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
      
      onAddAlert?.({
        type: 'info',
        title: 'Pair Code Copied',
        message: 'Pair code copied to clipboard. Use it with your agent.',
        source: 'Agent Pairing',
        priority: 'low'
      });
    }
  };

  const copyCommand = async (command) => {
    await navigator.clipboard.writeText(command);
    onAddAlert?.({
      type: 'info',
      title: 'Command Copied',
      message: 'Command copied to clipboard. Paste it in your terminal.',
      source: 'Agent Pairing',
      priority: 'low'
    });
  };

  const getCommands = () => {
    if (!pairCode) return {};
    
    return {
      windows: `csense-agent-gui.exe --pair ${pairCode}`,
      windowsGUI: `csense-agent-gui.exe --pair ${pairCode}`,
      macos: `./csense-agent-macos --pair ${pairCode}`,
      linux: `./csense-agent-linux --pair ${pairCode}`
    };
  };

  const commands = getCommands();

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white mb-2">Agent Pairing</h2>
        <p className="text-gray-400">
          Generate a pair code to securely connect your C.SENSE agent to this account.
        </p>
      </div>

      {/* Pair Code Generation */}
      <Card className="bg-gray-900 border-gray-700">
        <CardHeader>
          <CardTitle className="text-white flex items-center gap-2">
            <Wifi className="w-5 h-5" />
            Generate Pair Code
          </CardTitle>
          <CardDescription>
            Create a secure pairing code for your agent
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {pairCode ? (
            <div className="space-y-4">
              <div className="flex items-center justify-between p-4 bg-gray-800 rounded-lg border border-green-500/20">
                <div className="flex-1">
                  <div className="text-3xl font-mono text-green-400 tracking-wider">
                    {pairCode}
                  </div>
                  <div className="flex items-center gap-4 mt-2 text-sm text-gray-400">
                    <div className="flex items-center gap-1">
                      <Clock className="w-4 h-4" />
                      {timeRemaining === 'Expired' ? (
                        <span className="text-amber-400">Ready to use</span>
                      ) : (
                        <span>Expires in: {timeRemaining}</span>
                      )}
                    </div>
                  </div>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={copyPairCode}
                  className="ml-4"
                >
                  {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                </Button>
              </div>
              
              {timeRemaining === 'Expired' ? (
                <div className="text-sm text-amber-400 bg-amber-400/10 p-3 rounded-lg border border-amber-400/20">
                  🔗 Please use this to connect agent with your trusted devices
                </div>
              ) : (
                <>
                  <div className="text-sm text-blue-400 bg-blue-400/10 p-3 rounded-lg">
                    🔐 This is your personal pair code. Only you can use this code to connect agents to your account.
                  </div>
                  
                  <div className="text-sm text-yellow-400 bg-yellow-400/10 p-3 rounded-lg">
                    ⚠️ This code expires in 10 minutes. Generate a new one if needed.
                  </div>
                </>
              )}
            </div>
          ) : (
            <div className="text-center py-8">
              <WifiOff className="w-12 h-12 text-gray-500 mx-auto mb-4" />
              <p className="text-gray-400 mb-4">No active pair code</p>
            </div>
          )}
          
          <Button 
            onClick={generatePairCode} 
            disabled={loading}
            className="w-full bg-blue-600 hover:bg-blue-700"
          >
            {loading ? (
              <>
                <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                Connecting...
              </>
            ) : (
              <>
                <Wifi className="w-4 h-4 mr-2" />
                {pairCode ? 'Connect New Agent' : 'Connect Agent (Required)'}
              </>
            )}
          </Button>
          
          {!pairCode && (
            <div className="text-center text-sm text-amber-400 bg-amber-400/10 p-3 rounded-lg border border-amber-400/20 mt-3">
              ⚠️ Agent connection is mandatory to use C.SENSE features
            </div>
          )}
          
          {/* Support Information */}
          <div className="text-center text-xs text-gray-500 mt-3">
            Need help? Contact{' '}
            <a 
              href="mailto:support@csense.airivu.in" 
              className="text-blue-400 hover:text-blue-300 underline"
            >
              support@csense.airivu.in
            </a>
          </div>
        </CardContent>
      </Card>

      {/* Connection Commands */}
      {pairCode && (
        <Card className="bg-gray-900 border-gray-700">
          <CardHeader>
            <CardTitle className="text-white flex items-center gap-2">
              <Terminal className="w-5 h-5" />
              Connection Commands
            </CardTitle>
            <CardDescription>
              Use these commands to connect your agent
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 gap-4">
              {/* Windows GUI */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <h4 className="font-medium text-white">Windows (GUI Application)</h4>
                  <Badge className="bg-blue-600">Recommended</Badge>
                </div>
                <div className="flex items-center gap-2 p-3 bg-gray-800 rounded font-mono text-sm">
                  <code className="flex-1 text-green-400">{commands.windowsGUI}</code>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => copyCommand(commands.windowsGUI)}
                  >
                    <Copy className="w-4 h-4" />
                  </Button>
                </div>
                <div className="text-xs text-blue-400 mt-1">
                  ✨ Double-click the downloaded GUI executable and enter this pair code in the interface
                </div>
              </div>

              {/* Alternative method */}
              <div className="space-y-2">
                <h4 className="font-medium text-white">Alternative: Command Line</h4>
                <div className="flex items-center gap-2 p-3 bg-gray-800 rounded font-mono text-sm">
                  <code className="flex-1 text-green-400">{commands.windows}</code>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => copyCommand(commands.windows)}
                  >
                    <Copy className="w-4 h-4" />
                  </Button>
                </div>
                <div className="text-xs text-gray-400 mt-1">
                  Run this command in Command Prompt or PowerShell
                </div>
              </div>

              {/* macOS */}
              <div className="space-y-2">
                <h4 className="font-medium text-white">macOS / Linux</h4>
                <div className="flex items-center gap-2 p-3 bg-gray-800 rounded font-mono text-sm">
                  <code className="flex-1 text-green-400">{commands.macos}</code>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => copyCommand(commands.macos)}
                  >
                    <Copy className="w-4 h-4" />
                  </Button>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Pairing Instructions */}
      <Card className="bg-gray-900 border-gray-700">
        <CardHeader>
          <CardTitle className="text-white">Pairing Instructions</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="text-sm text-gray-300">
            <h4 className="font-medium text-white mb-3">How to pair your agent:</h4>
            <ol className="list-decimal list-inside space-y-2">
              <li>Download and install the C.SENSE agent on your target machine</li>
              <li>Generate a pair code using the button above</li>
              <li>Copy the appropriate command for your operating system</li>
              <li>Open a terminal/command prompt on your target machine</li>
              <li>Navigate to the folder containing the agent executable</li>
              <li>Paste and run the command</li>
              <li>The agent will connect and receive a permanent site token</li>
              <li>Future connections will use the saved token automatically</li>
            </ol>
          </div>
          
          <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg p-4">
            <h4 className="font-medium text-blue-400 mb-2">💡 Pro Tips:</h4>
            <ul className="text-sm text-gray-300 space-y-1">
              <li>• Use GUI mode for easier camera management</li>
              <li>• CLI mode is better for server deployments</li>
              <li>• The agent will auto-reconnect if the connection drops</li>
              <li>• You can run multiple agents with the same account</li>
            </ul>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}