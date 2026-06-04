import React from 'react';

const App: React.FC = () => {
  return (
    <div className="min-h-screen bg-gray-50">
      <div className="container mx-auto px-4 py-8">
        <div className="text-center">
          <h1 className="text-4xl font-bold text-gray-900 mb-4">
            🚀 Csense CRM
          </h1>
          <p className="text-lg text-gray-600 mb-8">
            Customer Relationship Management for AI Surveillance Platform
          </p>
          
          <div className="bg-white rounded-lg shadow-md p-6 max-w-2xl mx-auto">
            <h2 className="text-2xl font-semibold text-gray-800 mb-4">
              🎉 Project Setup Complete!
            </h2>
            
            <div className="text-left space-y-4">
              <div className="bg-blue-50 p-4 rounded-md">
                <h3 className="font-medium text-blue-900 mb-2">✅ Backend Features</h3>
                <ul className="text-sm text-blue-800 space-y-1">
                  <li>• FastAPI with JWT Authentication</li>
                  <li>• MongoDB Database Integration</li>
                  <li>• Customer & Device Management</li>
                  <li>• Alert System & Dashboard Analytics</li>
                  <li>• Role-based Access Control</li>
                </ul>
              </div>
              
              <div className="bg-green-50 p-4 rounded-md">
                <h3 className="font-medium text-green-900 mb-2">✅ Frontend Features</h3>
                <ul className="text-sm text-green-800 space-y-1">
                  <li>• React 18 with TypeScript</li>
                  <li>• Tailwind CSS Styling</li>
                  <li>• Responsive Design</li>
                  <li>• Component Architecture</li>
                  <li>• API Integration Ready</li>
                </ul>
              </div>
              
              <div className="bg-yellow-50 p-4 rounded-md">
                <h3 className="font-medium text-yellow-900 mb-2">🚀 Next Steps</h3>
                <ol className="text-sm text-yellow-800 space-y-1">
                  <li>1. Install dependencies: <code className="bg-yellow-200 px-1 rounded">npm install</code></li>
                  <li>2. Start the backend server (port 8000)</li>
                  <li>3. Start the frontend: <code className="bg-yellow-200 px-1 rounded">npm run dev</code></li>
                  <li>4. Access the full application with authentication</li>
                </ol>
              </div>
            </div>
            
            <div className="mt-6 p-4 bg-gray-50 rounded-md">
              <h3 className="font-medium text-gray-900 mb-2">📋 Default Admin Access</h3>
              <p className="text-sm text-gray-700">
                Email: <code className="bg-gray-200 px-1 rounded">admin@csense.ai</code><br />
                Password: <code className="bg-gray-200 px-1 rounded">admin123</code>
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default App;
