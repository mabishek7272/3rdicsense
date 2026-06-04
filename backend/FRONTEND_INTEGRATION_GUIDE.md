# Frontend Integration Guide for Enhanced Subuser Management & Use Case Registry

## Overview
This guide provides frontend developers with all the necessary information to integrate the new enhanced subuser management and dynamic use case registry system.

## File Structure Reference
```
backend/
├── subuser_service.py          # Subuser management logic
├── usecase_service.py          # Use case registry logic  
├── api_routes.py               # All API endpoints
├── database_migration.py       # Database setup script
└── main.py                     # Updated main application
```

## API Endpoints Reference

### Subuser Management APIs
**File Reference: `api_routes.py` - Subuser Management Routes**

#### Create Subuser
```javascript
POST /api/subusers/create/{parent_user_id}
Content-Type: application/json

{
  "email": "subuser@example.com",
  "name": "John Doe",
  "access_type": "camera_based", // "camera_based", "location_based", "usecase_based"
  "camera_ids": ["camera_id_1", "camera_id_2"], // For camera_based access
  "locations": ["Location A", "Location B"],     // For location_based access
  "usecase_ids": ["fire-detection", "anpr"]      // For usecase_based access
}
```

#### Get Parent's Subusers
```javascript
GET /api/subusers/{parent_user_id}
```

#### Update Subuser Permissions
```javascript
PUT /api/subusers/{subuser_id}/permissions
Content-Type: application/json

{
  "camera_ids": ["new_camera_id"],
  "locations": ["New Location"],
  "usecase_ids": ["new_usecase"]
}
```

#### Get Accessible Cameras for Subuser
```javascript
GET /api/subusers/cameras/accessible/{subuser_email}
```

#### Validate Camera Access
```javascript
GET /api/subusers/validate-camera-access/{subuser_email}/{camera_id}
```

### Use Case Management APIs
**File Reference: `api_routes.py` - Use Case Management Routes**

#### Get Default Use Cases
```javascript
GET /api/usecases/default
// Returns all default use cases available to everyone
```

#### Get User Available Use Cases
```javascript
GET /api/usecases/available/{user_id}
// Returns default + custom assigned use cases for user
```

#### Create Custom Use Case
```javascript
POST /api/usecases/create
Content-Type: application/json

{
  "usecase_id": "custom-detection-1",
  "name": "Custom Detection",
  "description": "Custom detection for specific needs",
  "model_class": "CustomDetectionModel"
}
```

#### Assign Use Case to User
```javascript
POST /api/usecases/assign
Content-Type: application/json

{
  "user_id": "user_id_here",
  "usecase_id": "custom-detection-1",
  "assigned_by_crm": false
}
```

### CRM Integration APIs
**File Reference: `api_routes.py` - CRM Integration Routes**

#### CRM Assign Use Case
```javascript
POST /api/crm/assign-usecase
Content-Type: application/json

{
  "user_id": "customer_id",
  "usecase_id": "premium-detection",
  "assigned_by_crm": true
}
```

#### Get Customer Use Cases (CRM)
```javascript
GET /api/crm/customers/{customer_id}/usecases
```

#### Get Customer Subusers (CRM)
```javascript
GET /api/crm/customers/{customer_id}/subusers
```

## Frontend Component Integration

### 1. Subuser Management Component
**Service Reference: `subuser_service.py`**

```javascript
// Example React component structure
const SubuserManagement = () => {
  const [subusers, setSubusers] = useState([]);
  const [accessType, setAccessType] = useState('camera_based');
  
  // Fetch subusers
  const fetchSubusers = async () => {
    const response = await fetch(`/api/subusers/${parentUserId}`);
    const data = await response.json();
    setSubusers(data.data);
  };
  
  // Create subuser with access type selection
  const createSubuser = async (subuserData) => {
    const response = await fetch(`/api/subusers/create/${parentUserId}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ...subuserData,
        access_type: accessType
      })
    });
    return response.json();
  };
  
  return (
    <div>
      {/* Access Type Selection */}
      <select value={accessType} onChange={(e) => setAccessType(e.target.value)}>
        <option value="camera_based">Camera-Based Access</option>
        <option value="location_based">Location-Based Access</option>
        <option value="usecase_based">Use Case-Based Access</option>
      </select>
      
      {/* Dynamic permission form based on access type */}
      {accessType === 'camera_based' && <CameraSelector />}
      {accessType === 'location_based' && <LocationSelector />}
      {accessType === 'usecase_based' && <UseCaseSelector />}
    </div>
  );
};
```

### 2. Use Case Management Component
**Service Reference: `usecase_service.py`**

```javascript
const UseCaseManagement = () => {
  const [defaultUseCases, setDefaultUseCases] = useState([]);
  const [userUseCases, setUserUseCases] = useState([]);
  
  // Fetch default use cases
  const fetchDefaultUseCases = async () => {
    const response = await fetch('/api/usecases/default');
    const data = await response.json();
    setDefaultUseCases(data.data);
  };
  
  // Fetch user-specific use cases
  const fetchUserUseCases = async (userId) => {
    const response = await fetch(`/api/usecases/available/${userId}`);
    const data = await response.json();
    setUserUseCases(data.data);
  };
  
  return (
    <div>
      <h3>Default Use Cases (Available to All)</h3>
      {defaultUseCases.map(usecase => (
        <div key={usecase.usecase_id}>
          <h4>{usecase.name}</h4>
          <p>{usecase.description}</p>
          <span>Default: {usecase.is_default ? 'Yes' : 'No'}</span>
        </div>
      ))}
      
      <h3>Custom Assigned Use Cases</h3>
      {userUseCases.filter(uc => !uc.is_default).map(usecase => (
        <div key={usecase.usecase_id}>
          <h4>{usecase.name}</h4>
          <p>{usecase.description}</p>
          <span>Custom Assignment</span>
        </div>
      ))}
    </div>
  );
};
```

### 3. Camera Assignment Component
**Updated to use new use case system**

```javascript
const CameraUseCaseAssignment = ({ cameraId }) => {
  const [availableUseCases, setAvailableUseCases] = useState([]);
  const [selectedUseCases, setSelectedUseCases] = useState([]);
  
  // Fetch available use cases for current user
  const fetchAvailableUseCases = async () => {
    const response = await fetch(`/api/usecases/available/${currentUserId}`);
    const data = await response.json();
    setAvailableUseCases(data.data);
  };
  
  // Assign multiple use cases to camera
  const assignUseCases = async () => {
    for (const usecaseId of selectedUseCases) {
      await fetch(`/api/cameras/${cameraId}/assign-usecase`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ usecase_id: usecaseId })
      });
    }
  };
  
  return (
    <div>
      <h3>Assign Use Cases to Camera</h3>
      {availableUseCases.map(usecase => (
        <label key={usecase.usecase_id}>
          <input
            type="checkbox"
            checked={selectedUseCases.includes(usecase.usecase_id)}
            onChange={(e) => {
              if (e.target.checked) {
                setSelectedUseCases([...selectedUseCases, usecase.usecase_id]);
              } else {
                setSelectedUseCases(selectedUseCases.filter(id => id !== usecase.usecase_id));
              }
            }}
          />
          {usecase.name} {usecase.is_default ? '(Default)' : '(Custom)'}
        </label>
      ))}
      <button onClick={assignUseCases}>Assign Selected Use Cases</button>
    </div>
  );
};
```

## Database Schema Reference

### New Collections
**Created by: `database_migration.py`**

#### subuser_management
```javascript
{
  _id: ObjectId,
  parent_user_id: ObjectId,
  subuser_email: String,
  subuser_name: String,
  access_type: String, // "camera_based", "location_based", "usecase_based"
  permissions: {
    camera_ids: [ObjectId],
    locations: [String],
    usecase_ids: [String]
  },
  is_active: Boolean,
  created_at: Date,
  updated_at: Date
}
```

#### usecase_registry
```javascript
{
  _id: ObjectId,
  usecase_id: String, // "fire-detection", "intrusion-detection", etc.
  name: String,
  description: String,
  is_default: Boolean,
  model_class: String,
  created_at: Date,
  updated_at: Date
}
```

#### customer_usecase_assignments
```javascript
{
  _id: ObjectId,
  user_id: ObjectId,
  usecase_id: String,
  assigned_by_crm: Boolean,
  assigned_at: Date,
  is_active: Boolean
}
```

### Updated Collections

#### users (Enhanced)
```javascript
{
  // ... existing fields ...
  subusers: [ObjectId], // References to subuser_management._id
  assigned_usecases: [String] // Custom use cases from CRM
}
```

#### cameras (Enhanced)
```javascript
{
  // ... existing fields ...
  assigned_usecase: [String], // Now references usecase_registry.usecase_id
  subuser_access: [ObjectId] // Which subusers can access this camera
}
```

## Error Handling

### Common Error Responses
```javascript
// Permission denied
{
  "success": false,
  "error": "No permission to access this resource",
  "code": 403
}

// Subuser not found
{
  "success": false,
  "error": "Subuser not found",
  "code": 404
}

// Use case not available
{
  "success": false,
  "error": "Use case not available for this user",
  "code": 400
}
```

### Frontend Error Handling Example
```javascript
const handleApiCall = async (apiCall) => {
  try {
    const response = await apiCall();
    const data = await response.json();
    
    if (!data.success) {
      throw new Error(data.error || 'API call failed');
    }
    
    return data;
  } catch (error) {
    console.error('API Error:', error);
    // Show user-friendly error message
    showErrorToast(error.message);
    return null;
  }
};
```

## Migration Instructions

### 1. Run Database Migration
```bash
cd csense/backend
python database_migration.py
```

### 2. Update Frontend API Calls
- Replace old subuser endpoints with new `/api/subusers/*` endpoints
- Update use case management to use `/api/usecases/*` endpoints
- Add support for three access types in subuser creation forms

### 3. Update State Management
```javascript
// Example Redux/Context updates
const initialState = {
  subusers: [],
  availableUseCases: [],
  userUseCases: [],
  subuserAccessType: 'camera_based'
};
```

## Testing Checklist

### Subuser Management
- [ ] Create subuser with camera-based access
- [ ] Create subuser with location-based access  
- [ ] Create subuser with usecase-based access
- [ ] Update subuser permissions
- [ ] Validate camera access for subusers
- [ ] Delete subuser

### Use Case Management
- [ ] Fetch default use cases
- [ ] Fetch user-specific use cases
- [ ] Create custom use case
- [ ] Assign use case to user
- [ ] Validate use case access

### CRM Integration
- [ ] CRM assign use case to customer
- [ ] Fetch customer use cases via CRM
- [ ] Fetch customer subusers via CRM

## Performance Considerations

1. **Caching**: Cache default use cases as they rarely change
2. **Pagination**: Implement pagination for large subuser lists
3. **Lazy Loading**: Load permissions only when needed
4. **Debouncing**: Debounce permission update calls

## Security Notes

1. **Access Control**: Always validate permissions on both frontend and backend
2. **Token Validation**: Ensure JWT tokens include necessary permission claims
3. **Input Validation**: Validate all user inputs before API calls
4. **Error Messages**: Don't expose sensitive information in error messages

This integration guide provides all necessary information for frontend developers to implement the enhanced subuser management and use case registry system. All backend services are decoupled and accessible through the documented API endpoints.