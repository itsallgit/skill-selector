# 7. Frontend Application Implementation

This section details the unified React frontend application, authentication integration, component structure, and deployment configuration.

---

## 7.1 Project Structure

### 7.1.1 Directory Layout

Create new unified frontend in `frontend/` (replaces separate selector and search frontends):

```
frontend/
├── public/
│   ├── index.html
│   ├── favicon.ico
│   └── manifest.json
├── src/
│   ├── index.tsx                   # App entry point
│   ├── App.tsx                     # Main app component with routing
│   ├── aws-exports.ts              # Cognito configuration
│   ├── config/
│   │   ├── api.ts                  # API client configuration
│   │   └── cognito.ts              # Cognito client setup
│   ├── components/
│   │   ├── common/
│   │   │   ├── Header.tsx          # Navigation bar with auth status
│   │   │   ├── Footer.tsx
│   │   │   ├── Loading.tsx         # Loading spinner
│   │   │   ├── ErrorBoundary.tsx   # Error handling wrapper
│   │   │   └── ProtectedRoute.tsx  # Auth guard for routes
│   │   ├── auth/
│   │   │   ├── LoginPage.tsx       # Azure AD login
│   │   │   ├── CallbackPage.tsx    # OAuth callback handler
│   │   │   └── LogoutPage.tsx      # Logout handler
│   │   ├── selector/
│   │   │   ├── SkillSelectorPage.tsx     # Main selector page (ported from vanilla JS)
│   │   │   ├── SkillsTree.tsx            # Hierarchical skill tree
│   │   │   ├── SelectedSkills.tsx        # Selected skills list
│   │   │   └── SkillCard.tsx             # Individual skill display
│   │   ├── search/
│   │   │   ├── SearchPage.tsx            # Search interface (from current React app)
│   │   │   ├── SearchForm.tsx            # Search criteria form
│   │   │   ├── SearchResults.tsx         # Results list
│   │   │   └── UserCard.tsx              # User result card
│   │   ├── profile/
│   │   │   ├── ProfilePage.tsx           # User profile view/edit
│   │   │   └── SkillsEditor.tsx          # Edit user skills
│   │   └── admin/
│   │       ├── AdminDashboard.tsx        # Admin landing page
│   │       ├── SkillsManagement.tsx      # Manage skills master
│   │       ├── EmbeddingsJobs.tsx        # View/trigger embeddings jobs
│   │       └── UsersManagement.tsx       # View users (future)
│   ├── hooks/
│   │   ├── useAuth.ts                    # Authentication hook
│   │   ├── useSkills.ts                  # Skills data hook
│   │   ├── useSearch.ts                  # Search functionality hook
│   │   └── useApi.ts                     # API client hook
│   ├── services/
│   │   ├── authService.ts                # Cognito integration
│   │   ├── apiService.ts                 # Backend API client
│   │   └── storageService.ts             # LocalStorage helpers
│   ├── types/
│   │   ├── skills.ts                     # Skills type definitions
│   │   ├── user.ts                       # User type definitions
│   │   └── api.ts                        # API request/response types
│   ├── utils/
│   │   ├── tokenManager.ts               # JWT token storage/refresh
│   │   └── errorHandler.ts               # Error formatting
│   └── styles/
│       ├── global.css                    # Global styles
│       └── variables.css                 # CSS variables (colors, spacing)
├── package.json
├── tsconfig.json
├── .env.development                      # Local dev config
├── .env.production                       # Production config (template)
└── Dockerfile
```

---

### 7.1.2 Key Files & Responsibilities

| File | Responsibility |
|------|----------------|
| `src/index.tsx` | React app entry point, Cognito provider setup |
| `src/App.tsx` | React Router configuration, layout, protected routes |
| `src/config/api.ts` | Axios client with auth interceptors |
| `src/services/authService.ts` | Cognito authentication methods (login, logout, token refresh) |
| `src/hooks/useAuth.ts` | Authentication state management |
| `src/components/selector/SkillSelectorPage.tsx` | Port of existing vanilla JS selector |
| `src/components/search/SearchPage.tsx` | Enhanced version of current React search |
| `src/components/profile/ProfilePage.tsx` | User profile management |
| `src/components/admin/AdminDashboard.tsx` | Admin-only features |

---

## 7.2 Technology Stack

### 7.2.1 Core Dependencies

**File**: `frontend/package.json`

```json
{
  "name": "skills-app-frontend",
  "version": "2.0.0",
  "private": true,
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.20.0",
    "@aws-amplify/auth": "^6.0.0",
    "@aws-amplify/ui-react": "^6.0.0",
    "aws-amplify": "^6.0.0",
    "axios": "^1.6.2",
    "typescript": "^5.3.3"
  },
  "devDependencies": {
    "@types/react": "^18.2.43",
    "@types/react-dom": "^18.2.17",
    "@types/node": "^20.10.4",
    "react-scripts": "5.0.1",
    "@testing-library/react": "^14.1.2",
    "@testing-library/jest-dom": "^6.1.5"
  },
  "scripts": {
    "start": "react-scripts start",
    "build": "react-scripts build",
    "test": "react-scripts test",
    "eject": "react-scripts eject"
  },
  "browserslist": {
    "production": [
      ">0.2%",
      "not dead",
      "not op_mini all"
    ],
    "development": [
      "last 1 chrome version",
      "last 1 firefox version",
      "last 1 safari version"
    ]
  }
}
```

**Key Libraries**:
- **React 18.2**: UI framework
- **React Router 6**: Client-side routing
- **AWS Amplify**: Cognito authentication
- **Axios**: HTTP client with interceptors
- **TypeScript**: Type safety

---

### 7.2.2 TypeScript Configuration

**File**: `frontend/tsconfig.json`

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "jsx": "react-jsx",
    "module": "ESNext",
    "moduleResolution": "node",
    "resolveJsonModule": true,
    "allowJs": true,
    "checkJs": false,
    "strict": true,
    "noImplicitAny": true,
    "strictNullChecks": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true,
    "allowSyntheticDefaultImports": true,
    "isolatedModules": true,
    "noEmit": true,
    "baseUrl": "src",
    "paths": {
      "@/*": ["./*"]
    }
  },
  "include": ["src"],
  "exclude": ["node_modules", "build"]
}
```

---

## 7.3 Authentication Integration

### 7.3.1 Cognito Configuration

**File**: `frontend/src/aws-exports.ts`

**Requirements**:
1. Configure Cognito User Pool ID and Client ID
2. Set OAuth configuration for Azure AD
3. Support environment-specific configuration

**Implementation**:

```typescript
const awsconfig = {
  Auth: {
    Cognito: {
      userPoolId: process.env.REACT_APP_COGNITO_USER_POOL_ID || '',
      userPoolClientId: process.env.REACT_APP_COGNITO_CLIENT_ID || '',
      region: process.env.REACT_APP_AWS_REGION || 'ap-southeast-2',
      
      loginWith: {
        oauth: {
          domain: process.env.REACT_APP_COGNITO_DOMAIN || '',
          scopes: ['openid', 'email', 'profile'],
          redirectSignIn: [
            window.location.origin + '/callback',
            'http://localhost:3000/callback',
          ],
          redirectSignOut: [
            window.location.origin,
            'http://localhost:3000',
          ],
          responseType: 'code', // Authorization Code Grant
        },
      },
    },
  },
};

export default awsconfig;
```

**Environment Variables** (`.env.development`):
```bash
REACT_APP_COGNITO_USER_POOL_ID=ap-southeast-2_XXXXXXXXX
REACT_APP_COGNITO_CLIENT_ID=1234567890abcdefghijk
REACT_APP_COGNITO_DOMAIN=skills-app-dev.auth.ap-southeast-2.amazoncognito.com
REACT_APP_AWS_REGION=ap-southeast-2
REACT_APP_API_BASE_URL=http://localhost:8000
```

**Environment Variables** (`.env.production`):
```bash
REACT_APP_COGNITO_USER_POOL_ID=${COGNITO_USER_POOL_ID}
REACT_APP_COGNITO_CLIENT_ID=${COGNITO_CLIENT_ID}
REACT_APP_COGNITO_DOMAIN=${COGNITO_DOMAIN}
REACT_APP_AWS_REGION=ap-southeast-2
REACT_APP_API_BASE_URL=/api
```

**Note**: Production values injected by CI/CD pipeline.

---

### 7.3.2 Auth Service

**File**: `frontend/src/services/authService.ts`

**Requirements**:
1. Login with Azure AD (via Cognito)
2. Logout
3. Get current user
4. Get access token
5. Refresh token
6. Check admin status

**Implementation**:

```typescript
import { Amplify } from 'aws-amplify';
import {
  signInWithRedirect,
  signOut,
  getCurrentUser,
  fetchAuthSession,
  fetchUserAttributes,
} from '@aws-amplify/auth';
import awsconfig from '../aws-exports';

// Configure Amplify
Amplify.configure(awsconfig);

export interface User {
  email: string;
  name: string;
  groups: string[];
  isAdmin: boolean;
}

class AuthService {
  /**
   * Initiate login with Azure AD via Cognito.
   */
  async login(): Promise<void> {
    try {
      await signInWithRedirect({
        provider: {
          custom: 'AzureAD', // SAML provider name configured in Cognito
        },
      });
    } catch (error) {
      console.error('Login failed:', error);
      throw error;
    }
  }

  /**
   * Logout user.
   */
  async logout(): Promise<void> {
    try {
      await signOut();
    } catch (error) {
      console.error('Logout failed:', error);
      throw error;
    }
  }

  /**
   * Get current authenticated user.
   */
  async getCurrentUser(): Promise<User | null> {
    try {
      const user = await getCurrentUser();
      const attributes = await fetchUserAttributes();
      const session = await fetchAuthSession();
      
      const idToken = session.tokens?.idToken;
      const groups = (idToken?.payload['cognito:groups'] as string[]) || [];
      
      return {
        email: attributes.email || '',
        name: attributes.name || attributes.email || '',
        groups,
        isAdmin: groups.includes('admins'),
      };
    } catch (error) {
      console.error('Failed to get current user:', error);
      return null;
    }
  }

  /**
   * Get access token for API requests.
   */
  async getAccessToken(): Promise<string | null> {
    try {
      const session = await fetchAuthSession();
      return session.tokens?.accessToken?.toString() || null;
    } catch (error) {
      console.error('Failed to get access token:', error);
      return null;
    }
  }

  /**
   * Check if user is authenticated.
   */
  async isAuthenticated(): Promise<boolean> {
    try {
      await getCurrentUser();
      return true;
    } catch {
      return false;
    }
  }

  /**
   * Check if user is admin.
   */
  async isAdmin(): Promise<boolean> {
    const user = await this.getCurrentUser();
    return user?.isAdmin || false;
  }
}

export default new AuthService();
```

**Acceptance Criteria**:
- ✅ Login redirects to Azure AD via Cognito
- ✅ Logout clears session
- ✅ getCurrentUser returns user info with groups
- ✅ getAccessToken returns JWT for API calls
- ✅ isAdmin checks group membership

---

### 7.3.3 Authentication Hook

**File**: `frontend/src/hooks/useAuth.ts`

**Requirements**:
1. Provide authentication context to components
2. Handle login/logout actions
3. Manage loading and error states
4. Persist user state

**Implementation**:

```typescript
import { useState, useEffect, createContext, useContext, ReactNode } from 'react';
import authService, { User } from '../services/authService';

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  isAdmin: boolean;
  login: () => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Check authentication status on mount
    checkAuth();
  }, []);

  const checkAuth = async () => {
    setIsLoading(true);
    try {
      const currentUser = await authService.getCurrentUser();
      setUser(currentUser);
    } catch (error) {
      console.error('Auth check failed:', error);
      setUser(null);
    } finally {
      setIsLoading(false);
    }
  };

  const login = async () => {
    await authService.login();
  };

  const logout = async () => {
    await authService.logout();
    setUser(null);
  };

  const refreshUser = async () => {
    const currentUser = await authService.getCurrentUser();
    setUser(currentUser);
  };

  const value: AuthContextType = {
    user,
    isLoading,
    isAuthenticated: !!user,
    isAdmin: user?.isAdmin || false,
    login,
    logout,
    refreshUser,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
```

**Usage in Components**:
```typescript
import { useAuth } from '../hooks/useAuth';

function MyComponent() {
  const { user, isAuthenticated, login, logout } = useAuth();
  
  if (!isAuthenticated) {
    return <button onClick={login}>Login</button>;
  }
  
  return (
    <div>
      <p>Welcome, {user?.name}!</p>
      <button onClick={logout}>Logout</button>
    </div>
  );
}
```

**Acceptance Criteria**:
- ✅ Provides authentication state to all components
- ✅ Automatically checks auth status on mount
- ✅ Provides login/logout methods
- ✅ Handles loading states
- ✅ Exposes isAdmin flag for conditional rendering

---

### 7.3.4 Protected Route Component

**File**: `frontend/src/components/common/ProtectedRoute.tsx`

**Requirements**:
1. Wrap routes that require authentication
2. Redirect to login if not authenticated
3. Support admin-only routes

**Implementation**:

```typescript
import { ReactNode } from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import Loading from './Loading';

interface ProtectedRouteProps {
  children: ReactNode;
  requireAdmin?: boolean;
}

export default function ProtectedRoute({ children, requireAdmin = false }: ProtectedRouteProps) {
  const { isAuthenticated, isAdmin, isLoading } = useAuth();

  if (isLoading) {
    return <Loading />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (requireAdmin && !isAdmin) {
    return <Navigate to="/" replace />;
  }

  return <>{children}</>;
}
```

**Usage in Router**:
```typescript
<Route
  path="/profile"
  element={
    <ProtectedRoute>
      <ProfilePage />
    </ProtectedRoute>
  }
/>

<Route
  path="/admin"
  element={
    <ProtectedRoute requireAdmin>
      <AdminDashboard />
    </ProtectedRoute>
  }
/>
```

**Acceptance Criteria**:
- ✅ Redirects unauthenticated users to login
- ✅ Redirects non-admin users from admin routes
- ✅ Shows loading state while checking auth
- ✅ Renders children when authorized

---

## 7.4 API Client Configuration

### 7.4.1 Axios Instance

**File**: `frontend/src/config/api.ts`

**Requirements**:
1. Create Axios instance with base URL
2. Add request interceptor to attach JWT token
3. Add response interceptor for error handling
4. Handle token refresh

**Implementation**:

```typescript
import axios, { AxiosInstance, InternalAxiosRequestConfig } from 'axios';
import authService from '../services/authService';

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || '/api';

const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor: Add JWT token
apiClient.interceptors.request.use(
  async (config: InternalAxiosRequestConfig) => {
    const token = await authService.getAccessToken();
    
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor: Handle errors
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // If 401 and not already retried, try to refresh token
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        // Amplify handles token refresh automatically
        const newToken = await authService.getAccessToken();
        
        if (newToken) {
          originalRequest.headers.Authorization = `Bearer ${newToken}`;
          return apiClient(originalRequest);
        }
      } catch (refreshError) {
        // Refresh failed, redirect to login
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }

    // Handle other errors
    if (error.response?.status === 403) {
      console.error('Forbidden: Insufficient permissions');
    }

    return Promise.reject(error);
  }
);

export default apiClient;
```

**Acceptance Criteria**:
- ✅ Base URL configured from environment
- ✅ JWT token automatically attached to requests
- ✅ 401 errors trigger token refresh
- ✅ Failed token refresh redirects to login
- ✅ Error responses logged and propagated

---

### 7.4.2 API Service

**File**: `frontend/src/services/apiService.ts`

**Requirements**:
1. Wrapper methods for all backend endpoints
2. Type-safe request/response interfaces
3. Error handling

**Implementation**:

```typescript
import apiClient from '../config/api';
import {
  SkillsResponse,
  FlatSkillsResponse,
  UserProfileResponse,
  UpdateUserSkillsRequest,
  SearchRequest,
  SearchResponse,
  ConfigResponse,
  TriggerEmbeddingsResponse,
  EmbeddingsJobStatus,
} from '../types/api';

class ApiService {
  // ==================== Skills ====================
  
  async getSkills(): Promise<SkillsResponse> {
    const response = await apiClient.get<SkillsResponse>('/skills');
    return response.data;
  }

  async getFlatSkills(): Promise<FlatSkillsResponse> {
    const response = await apiClient.get<FlatSkillsResponse>('/skills/flat');
    return response.data;
  }

  // ==================== Users ====================
  
  async getUserProfile(): Promise<UserProfileResponse> {
    const response = await apiClient.get<UserProfileResponse>('/users/me');
    return response.data;
  }

  async updateUserSkills(request: UpdateUserSkillsRequest): Promise<UserProfileResponse> {
    const response = await apiClient.put<UserProfileResponse>('/users/me/skills', request);
    return response.data;
  }

  // ==================== Search ====================
  
  async searchUsers(request: SearchRequest): Promise<SearchResponse> {
    const response = await apiClient.post<SearchResponse>('/search', request);
    return response.data;
  }

  // ==================== Config ====================
  
  async getSkillLevels(): Promise<ConfigResponse> {
    const response = await apiClient.get<ConfigResponse>('/config/skill-levels');
    return response.data;
  }

  async getSkillRatings(): Promise<ConfigResponse> {
    const response = await apiClient.get<ConfigResponse>('/config/skill-ratings');
    return response.data;
  }

  // ==================== Admin ====================
  
  async updateSkillsMaster(skills: any): Promise<SkillsResponse> {
    const response = await apiClient.post<SkillsResponse>('/admin/skills', { skills });
    return response.data;
  }

  async forceRefreshCache(): Promise<{ message: string }> {
    const response = await apiClient.post<{ message: string }>('/admin/cache/refresh');
    return response.data;
  }

  async triggerEmbeddings(reason?: string): Promise<TriggerEmbeddingsResponse> {
    const response = await apiClient.post<TriggerEmbeddingsResponse>('/admin/embeddings/trigger', { reason });
    return response.data;
  }

  async getEmbeddingsJobStatus(jobId: string): Promise<EmbeddingsJobStatus> {
    const response = await apiClient.get<EmbeddingsJobStatus>(`/admin/embeddings/jobs/${jobId}`);
    return response.data;
  }

  async listEmbeddingsJobs(limit: number = 10): Promise<{ jobs: EmbeddingsJobStatus[] }> {
    const response = await apiClient.get<{ jobs: EmbeddingsJobStatus[] }>('/admin/embeddings/jobs', {
      params: { limit },
    });
    return response.data;
  }
}

export default new ApiService();
```

**Acceptance Criteria**:
- ✅ All endpoints from Section 4 wrapped
- ✅ Type-safe interfaces for requests/responses
- ✅ Uses configured Axios instance
- ✅ Error handling delegated to interceptor

---

## 7.5 Core Components

### 7.5.1 App Component with Routing

**File**: `frontend/src/App.tsx`

**Requirements**:
1. Set up React Router with all routes
2. Wrap app with AuthProvider
3. Define protected routes
4. Include header/footer layout

**Implementation**:

```typescript
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './hooks/useAuth';
import Header from './components/common/Header';
import Footer from './components/common/Footer';
import ProtectedRoute from './components/common/ProtectedRoute';
import LoginPage from './components/auth/LoginPage';
import CallbackPage from './components/auth/CallbackPage';
import HomePage from './components/HomePage';
import SkillSelectorPage from './components/selector/SkillSelectorPage';
import SearchPage from './components/search/SearchPage';
import ProfilePage from './components/profile/ProfilePage';
import AdminDashboard from './components/admin/AdminDashboard';
import ErrorBoundary from './components/common/ErrorBoundary';
import './styles/global.css';

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
          <div className="app">
            <Header />
            
            <main className="main-content">
              <Routes>
                {/* Public Routes */}
                <Route path="/" element={<HomePage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/callback" element={<CallbackPage />} />
                
                {/* Protected Routes */}
                <Route
                  path="/selector"
                  element={
                    <ProtectedRoute>
                      <SkillSelectorPage />
                    </ProtectedRoute>
                  }
                />
                
                <Route
                  path="/search"
                  element={
                    <ProtectedRoute>
                      <SearchPage />
                    </ProtectedRoute>
                  }
                />
                
                <Route
                  path="/profile"
                  element={
                    <ProtectedRoute>
                      <ProfilePage />
                    </ProtectedRoute>
                  }
                />
                
                {/* Admin Routes */}
                <Route
                  path="/admin/*"
                  element={
                    <ProtectedRoute requireAdmin>
                      <AdminDashboard />
                    </ProtectedRoute>
                  }
                />
                
                {/* Catch all */}
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </main>
            
            <Footer />
          </div>
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  );
}
```

**Acceptance Criteria**:
- ✅ All routes defined (public, protected, admin)
- ✅ AuthProvider wraps entire app
- ✅ ProtectedRoute guards authenticated pages
- ✅ Header and footer included in layout
- ✅ ErrorBoundary catches runtime errors
- ✅ Catch-all route redirects to home

---

### 7.5.2 Header Component

**File**: `frontend/src/components/common/Header.tsx`

**Requirements**:
1. Display app logo and title
2. Navigation links (home, selector, search, profile, admin)
3. Show user name and logout button when authenticated
4. Conditional rendering based on auth status

**Implementation**:

```typescript
import { Link } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';

export default function Header() {
  const { user, isAuthenticated, isAdmin, login, logout } = useAuth();

  return (
    <header className="header">
      <div className="header-container">
        <div className="header-left">
          <Link to="/" className="logo">
            <h1>Skills App</h1>
          </Link>
          
          {isAuthenticated && (
            <nav className="nav">
              <Link to="/selector" className="nav-link">Skill Selector</Link>
              <Link to="/search" className="nav-link">Search</Link>
              <Link to="/profile" className="nav-link">My Profile</Link>
              {isAdmin && <Link to="/admin" className="nav-link">Admin</Link>}
            </nav>
          )}
        </div>
        
        <div className="header-right">
          {isAuthenticated ? (
            <>
              <span className="user-name">{user?.name}</span>
              <button onClick={logout} className="btn btn-secondary">
                Logout
              </button>
            </>
          ) : (
            <button onClick={login} className="btn btn-primary">
              Login
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
```

**Acceptance Criteria**:
- ✅ Logo and title link to home
- ✅ Navigation links shown only when authenticated
- ✅ Admin link shown only for admins
- ✅ User name displayed when logged in
- ✅ Login/Logout button based on auth status

---

### 7.5.3 Skill Selector Page

**File**: `frontend/src/components/selector/SkillSelectorPage.tsx`

**Requirements**:
1. Port existing skill selector from `skill-selector/frontend/app.js`
2. Convert to React components
3. Integrate with backend API for skills and user profile
4. Save selected skills to backend

**High-Level Structure**:

```typescript
import { useState, useEffect } from 'react';
import apiService from '../../services/apiService';
import SkillsTree from './SkillsTree';
import SelectedSkills from './SelectedSkills';
import Loading from '../common/Loading';
import { Skill, UserSkill } from '../../types/skills';

export default function SkillSelectorPage() {
  const [skillsTaxonomy, setSkillsTaxonomy] = useState<any>(null);
  const [skillLevels, setSkillLevels] = useState<any>(null);
  const [skillRatings, setSkillRatings] = useState<any>(null);
  const [selectedSkills, setSelectedSkills] = useState<UserSkill[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setIsLoading(true);
    try {
      // Load skills taxonomy
      const skillsResponse = await apiService.getSkills();
      setSkillsTaxonomy(skillsResponse.skills);

      // Load config
      const levelsResponse = await apiService.getSkillLevels();
      setSkillLevels(levelsResponse.config);

      const ratingsResponse = await apiService.getSkillRatings();
      setSkillRatings(ratingsResponse.config);

      // Load user's current skills
      const profileResponse = await apiService.getUserProfile();
      setSelectedSkills(profileResponse.skills || []);
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSkillSelect = (skill: Skill, level: number, rating: number) => {
    // Add or update skill in selected list
    const existing = selectedSkills.find(s => s.skillId === skill.id);
    
    if (existing) {
      // Update existing
      setSelectedSkills(selectedSkills.map(s =>
        s.skillId === skill.id ? { ...s, level, rating } : s
      ));
    } else {
      // Add new
      setSelectedSkills([...selectedSkills, {
        skillId: skill.id,
        skillName: skill.name,
        level,
        rating,
      }]);
    }
  };

  const handleSkillRemove = (skillId: string) => {
    setSelectedSkills(selectedSkills.filter(s => s.skillId !== skillId));
  };

  const handleSave = async () => {
    setIsSaving(true);
    try {
      await apiService.updateUserSkills({ skills: selectedSkills });
      alert('Skills saved successfully!');
    } catch (error) {
      console.error('Failed to save skills:', error);
      alert('Failed to save skills');
    } finally {
      setIsSaving(false);
    }
  };

  if (isLoading) {
    return <Loading />;
  }

  return (
    <div className="skill-selector-page">
      <h2>Select Your Skills</h2>
      
      <div className="selector-layout">
        <div className="skills-tree-panel">
          <SkillsTree
            taxonomy={skillsTaxonomy}
            levels={skillLevels}
            ratings={skillRatings}
            selectedSkills={selectedSkills}
            onSkillSelect={handleSkillSelect}
          />
        </div>
        
        <div className="selected-skills-panel">
          <SelectedSkills
            skills={selectedSkills}
            levels={skillLevels}
            ratings={skillRatings}
            onSkillRemove={handleSkillRemove}
          />
          
          <button
            onClick={handleSave}
            disabled={isSaving}
            className="btn btn-primary btn-large"
          >
            {isSaving ? 'Saving...' : 'Save Skills'}
          </button>
        </div>
      </div>
    </div>
  );
}
```

**Port from Vanilla JS**:
- Existing logic in `skill-selector/frontend/app.js` (lines 1-1555)
- Convert DOM manipulation to React state
- Convert event listeners to React event handlers
- Replace XHR with API service calls
- Reuse existing CSS from `skill-selector/frontend/styles.css`

**Acceptance Criteria**:
- ✅ Skills taxonomy loaded from backend
- ✅ User's current skills loaded and pre-selected
- ✅ Hierarchical tree navigation (categories → subcategories → skills)
- ✅ Skill selection with level and rating dropdowns
- ✅ Selected skills displayed in sidebar
- ✅ Save button persists skills to backend
- ✅ Loading states during data fetch and save

---

### 7.5.4 Search Page

**File**: `frontend/src/components/search/SearchPage.tsx`

**Requirements**:
1. Enhance existing search page from `skill-search/frontend/src/components/SearchPage.js`
2. Use new API client with authentication
3. Add required vs. nice-to-have skills separation
4. Display search results with score breakdown

**Enhanced Structure**:

```typescript
import { useState } from 'react';
import SearchForm from './SearchForm';
import SearchResults from './SearchResults';
import apiService from '../../services/apiService';
import { SearchRequest, SearchResult } from '../../types/api';

export default function SearchPage() {
  const [results, setResults] = useState<SearchResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async (request: SearchRequest) => {
    setIsSearching(true);
    setError(null);
    
    try {
      const response = await apiService.searchUsers(request);
      setResults(response.results);
    } catch (err: any) {
      console.error('Search failed:', err);
      setError(err.response?.data?.detail || 'Search failed');
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <div className="search-page">
      <h2>Search for Users by Skills</h2>
      
      <SearchForm onSearch={handleSearch} isLoading={isSearching} />
      
      {error && (
        <div className="alert alert-error">
          {error}
        </div>
      )}
      
      <SearchResults results={results} />
    </div>
  );
}
```

**SearchForm Component**:

```typescript
import { useState, useEffect } from 'react';
import apiService from '../../services/apiService';
import { SearchRequest } from '../../types/api';
import { FlatSkill } from '../../types/skills';

interface SearchFormProps {
  onSearch: (request: SearchRequest) => void;
  isLoading: boolean;
}

export default function SearchForm({ onSearch, isLoading }: SearchFormProps) {
  const [flatSkills, setFlatSkills] = useState<FlatSkill[]>([]);
  const [requiredSkills, setRequiredSkills] = useState<string[]>([]);
  const [niceToHaveSkills, setNiceToHaveSkills] = useState<string[]>([]);

  useEffect(() => {
    // Load flat skills for dropdown
    apiService.getFlatSkills().then(response => {
      setFlatSkills(response.skills);
    });
  }, []);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    if (requiredSkills.length === 0) {
      alert('Please select at least one required skill');
      return;
    }
    
    onSearch({
      requiredSkills,
      niceToHaveSkills,
      limit: 50,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="search-form">
      <div className="form-group">
        <label>Required Skills *</label>
        <select
          multiple
          value={requiredSkills}
          onChange={(e) => setRequiredSkills(Array.from(e.target.selectedOptions, option => option.value))}
          className="form-control"
        >
          {flatSkills.map(skill => (
            <option key={skill.id} value={skill.id}>
              {skill.path}
            </option>
          ))}
        </select>
        <small>Hold Ctrl/Cmd to select multiple</small>
      </div>

      <div className="form-group">
        <label>Nice-to-Have Skills</label>
        <select
          multiple
          value={niceToHaveSkills}
          onChange={(e) => setNiceToHaveSkills(Array.from(e.target.selectedOptions, option => option.value))}
          className="form-control"
        >
          {flatSkills.map(skill => (
            <option key={skill.id} value={skill.id}>
              {skill.path}
            </option>
          ))}
        </select>
      </div>

      <button type="submit" disabled={isLoading} className="btn btn-primary">
        {isLoading ? 'Searching...' : 'Search'}
      </button>
    </form>
  );
}
```

**SearchResults Component**:

```typescript
import { SearchResult } from '../../types/api';
import UserCard from './UserCard';

interface SearchResultsProps {
  results: SearchResult[];
}

export default function SearchResults({ results }: SearchResultsProps) {
  if (results.length === 0) {
    return <div className="no-results">No results yet. Try searching!</div>;
  }

  return (
    <div className="search-results">
      <h3>Found {results.length} matching users</h3>
      
      <div className="results-list">
        {results.map(result => (
          <UserCard key={result.email} result={result} />
        ))}
      </div>
    </div>
  );
}
```

**UserCard Component**:

```typescript
import { SearchResult } from '../../types/api';

interface UserCardProps {
  result: SearchResult;
}

export default function UserCard({ result }: UserCardProps) {
  return (
    <div className="user-card">
      <div className="user-header">
        <h4>{result.name}</h4>
        <span className="user-email">{result.email}</span>
      </div>
      
      <div className="match-score">
        <div className="score-label">Match Score</div>
        <div className="score-value">{result.matchScore.toFixed(1)}%</div>
      </div>
      
      <div className="score-breakdown">
        <div className="score-item">
          <span>Required Coverage:</span>
          <strong>{result.requiredCoverage.toFixed(0)}%</strong>
        </div>
        <div className="score-item">
          <span>Nice-to-Have Coverage:</span>
          <strong>{result.niceToHaveCoverage.toFixed(0)}%</strong>
        </div>
        <div className="score-item">
          <span>Average Expertise:</span>
          <strong>{result.averageExpertise.toFixed(1)}/5</strong>
        </div>
      </div>
      
      <div className="user-skills">
        <h5>Skills ({result.skills.length})</h5>
        <div className="skills-list">
          {result.skills.slice(0, 10).map(skill => (
            <span key={skill.skillId} className="skill-badge">
              {skill.skillName} (L{skill.level})
            </span>
          ))}
          {result.skills.length > 10 && (
            <span className="skill-badge more">+{result.skills.length - 10} more</span>
          )}
        </div>
      </div>
    </div>
  );
}
```

**Acceptance Criteria**:
- ✅ Search form with required and nice-to-have skills
- ✅ Skills loaded from backend API
- ✅ Search request sent with authentication
- ✅ Results displayed with score breakdown
- ✅ Loading states during search
- ✅ Error handling and display

---

---

### 7.5.5 Profile Page

**File**: `frontend/src/components/profile/ProfilePage.tsx`

**Requirements**:
1. Display user profile information
2. Show user's selected skills
3. Link to skill selector for editing

**Implementation**:

```typescript
import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import apiService from '../../services/apiService';
import Loading from '../common/Loading';
import { UserProfile } from '../../types/user';

export default function ProfilePage() {
  const { user } = useAuth();
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadProfile();
  }, []);

  const loadProfile = async () => {
    setIsLoading(true);
    try {
      const response = await apiService.getUserProfile();
      setProfile(response);
    } catch (error) {
      console.error('Failed to load profile:', error);
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return <Loading />;
  }

  if (!profile) {
    return <div>Failed to load profile</div>;
  }

  return (
    <div className="profile-page">
      <h2>My Profile</h2>
      
      <div className="profile-card">
        <div className="profile-info">
          <h3>{profile.name}</h3>
          <p className="email">{profile.email}</p>
        </div>
        
        <div className="profile-skills">
          <div className="skills-header">
            <h4>My Skills ({profile.skills?.length || 0})</h4>
            <Link to="/selector" className="btn btn-primary">
              Edit Skills
            </Link>
          </div>
          
          {(!profile.skills || profile.skills.length === 0) ? (
            <p className="no-skills">
              You haven't selected any skills yet.{' '}
              <Link to="/selector">Add your skills</Link>
            </p>
          ) : (
            <div className="skills-grid">
              {profile.skills.map(skill => (
                <div key={skill.skillId} className="skill-item">
                  <div className="skill-name">{skill.skillName}</div>
                  <div className="skill-meta">
                    Level {skill.level} | Rating {skill.rating}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
```

**Acceptance Criteria**:
- ✅ Displays user name and email
- ✅ Lists user's selected skills with levels and ratings
- ✅ Link to skill selector for editing
- ✅ Handles empty skills list

---

### 7.5.6 Admin Dashboard

**File**: `frontend/src/components/admin/AdminDashboard.tsx`

**Requirements**:
1. Landing page for admin features
2. Links to skills management and embeddings jobs
3. Quick actions (force cache refresh, trigger embeddings)

**Implementation**:

```typescript
import { useState } from 'react';
import { Link, Routes, Route } from 'react-router-dom';
import apiService from '../../services/apiService';
import SkillsManagement from './SkillsManagement';
import EmbeddingsJobs from './EmbeddingsJobs';

export default function AdminDashboard() {
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const handleForceRefresh = async () => {
    setIsRefreshing(true);
    try {
      const response = await apiService.forceRefreshCache();
      setMessage(response.message);
      setTimeout(() => setMessage(null), 3000);
    } catch (error) {
      console.error('Failed to refresh cache:', error);
    } finally {
      setIsRefreshing(false);
    }
  };

  return (
    <div className="admin-dashboard">
      <Routes>
        <Route index element={<AdminHome onForceRefresh={handleForceRefresh} isRefreshing={isRefreshing} message={message} />} />
        <Route path="skills" element={<SkillsManagement />} />
        <Route path="embeddings" element={<EmbeddingsJobs />} />
      </Routes>
    </div>
  );
}

function AdminHome({ onForceRefresh, isRefreshing, message }: any) {
  return (
    <>
      <h2>Admin Dashboard</h2>
      
      {message && (
        <div className="alert alert-success">{message}</div>
      )}
      
      <div className="admin-cards">
        <div className="admin-card">
          <h3>Skills Management</h3>
          <p>Manage the skills master taxonomy</p>
          <Link to="/admin/skills" className="btn btn-primary">
            Manage Skills
          </Link>
        </div>
        
        <div className="admin-card">
          <h3>Embeddings Jobs</h3>
          <p>View and trigger embeddings generation</p>
          <Link to="/admin/embeddings" className="btn btn-primary">
            View Jobs
          </Link>
        </div>
        
        <div className="admin-card">
          <h3>Cache Management</h3>
          <p>Force refresh backend cache</p>
          <button
            onClick={onForceRefresh}
            disabled={isRefreshing}
            className="btn btn-secondary"
          >
            {isRefreshing ? 'Refreshing...' : 'Force Refresh'}
          </button>
        </div>
      </div>
    </>
  );
}
```

---

**File**: `frontend/src/components/admin/EmbeddingsJobs.tsx`

**Requirements**:
1. List recent embeddings jobs
2. Show job status (PENDING, RUNNING, COMPLETED, FAILED)
3. Trigger new embeddings generation

**Implementation**:

```typescript
import { useState, useEffect } from 'react';
import apiService from '../../services/apiService';
import { EmbeddingsJobStatus } from '../../types/api';
import Loading from '../common/Loading';

export default function EmbeddingsJobs() {
  const [jobs, setJobs] = useState<EmbeddingsJobStatus[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isTriggeringJob, setIsTriggeringJob] = useState(false);

  useEffect(() => {
    loadJobs();
  }, []);

  const loadJobs = async () => {
    setIsLoading(true);
    try {
      const response = await apiService.listEmbeddingsJobs(20);
      setJobs(response.jobs);
    } catch (error) {
      console.error('Failed to load jobs:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleTriggerJob = async () => {
    if (!confirm('Generate embeddings for all users? This may take several minutes.')) {
      return;
    }

    setIsTriggeringJob(true);
    try {
      const response = await apiService.triggerEmbeddings('Manual trigger from admin UI');
      alert(`Job started: ${response.jobId}`);
      loadJobs(); // Refresh list
    } catch (error: any) {
      console.error('Failed to trigger job:', error);
      alert(`Failed to start job: ${error.response?.data?.detail || error.message}`);
    } finally {
      setIsTriggeringJob(false);
    }
  };

  if (isLoading) {
    return <Loading />;
  }

  return (
    <div className="embeddings-jobs">
      <div className="page-header">
        <h2>Embeddings Jobs</h2>
        <button
          onClick={handleTriggerJob}
          disabled={isTriggeringJob}
          className="btn btn-primary"
        >
          {isTriggeringJob ? 'Starting...' : 'Trigger New Job'}
        </button>
      </div>

      {jobs.length === 0 ? (
        <div className="no-jobs">No embeddings jobs yet</div>
      ) : (
        <table className="jobs-table">
          <thead>
            <tr>
              <th>Job ID</th>
              <th>Status</th>
              <th>Started At</th>
              <th>Completed At</th>
              <th>Triggered By</th>
              <th>Total Embeddings</th>
            </tr>
          </thead>
          <tbody>
            {jobs.map(job => (
              <tr key={job.jobId}>
                <td><code>{job.jobId.slice(0, 8)}</code></td>
                <td>
                  <span className={`status-badge status-${job.status.toLowerCase()}`}>
                    {job.status}
                  </span>
                </td>
                <td>{new Date(job.startedAt).toLocaleString()}</td>
                <td>{job.completedAt ? new Date(job.completedAt).toLocaleString() : '-'}</td>
                <td>{job.triggeredBy}</td>
                <td>{job.totalEmbeddings || '-'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
```

**Acceptance Criteria**:
- ✅ Lists recent embeddings jobs
- ✅ Shows job status with color coding
- ✅ Trigger button starts new job
- ✅ Confirmation dialog before triggering
- ✅ Auto-refresh after job trigger

---

## 7.6 Type Definitions

### 7.6.1 Skills Types

**File**: `frontend/src/types/skills.ts`

```typescript
export interface Skill {
  id: string;
  name: string;
  path?: string;
  type: 'category' | 'skill';
}

export interface FlatSkill extends Skill {
  path: string;
}

export interface UserSkill {
  skillId: string;
  skillName: string;
  level: number;
  rating: number;
}

export interface SkillLevel {
  level: number;
  name: string;
  emoji: string;
}

export interface SkillRating {
  rating: number;
  name: string;
  description: string;
  color: string;
}
```

---

### 7.6.2 User Types

**File**: `frontend/src/types/user.ts`

```typescript
import { UserSkill } from './skills';

export interface UserProfile {
  email: string;
  name: string;
  skills: UserSkill[];
  createdAt: string;
  updatedAt: string;
}
```

---

### 7.6.3 API Types

**File**: `frontend/src/types/api.ts`

```typescript
import { Skill, FlatSkill, UserSkill, SkillLevel, SkillRating } from './skills';
import { UserProfile } from './user';

// ==================== Skills ====================

export interface SkillsResponse {
  skills: any; // Hierarchical taxonomy
}

export interface FlatSkillsResponse {
  skills: FlatSkill[];
}

// ==================== Users ====================

export interface UserProfileResponse extends UserProfile {}

export interface UpdateUserSkillsRequest {
  skills: UserSkill[];
}

// ==================== Search ====================

export interface SearchRequest {
  requiredSkills: string[];
  niceToHaveSkills: string[];
  limit?: number;
}

export interface SearchResult {
  email: string;
  name: string;
  skills: UserSkill[];
  matchScore: number;
  requiredCoverage: number;
  niceToHaveCoverage: number;
  averageExpertise: number;
}

export interface SearchResponse {
  results: SearchResult[];
  count: number;
}

// ==================== Config ====================

export interface ConfigResponse {
  config: SkillLevel[] | SkillRating[];
}

// ==================== Admin ====================

export interface TriggerEmbeddingsResponse {
  jobId: string;
  status: string;
  message: string;
}

export interface EmbeddingsJobStatus {
  jobId: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED';
  triggeredBy: string;
  reason: string;
  startedAt: string;
  completedAt?: string;
  embeddingsFileKey?: string;
  totalEmbeddings?: number;
  error?: string;
}
```

---

## 7.7 Styling

### 7.7.1 Global Styles

**File**: `frontend/src/styles/global.css`

**Requirements**:
1. Import CSS variables
2. Define base typography
3. Define common component styles (buttons, forms, cards)
4. Responsive design

**Key Sections**:

```css
@import './variables.css';

* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
  font-size: 16px;
  line-height: 1.5;
  color: var(--color-text);
  background-color: var(--color-background);
}

.app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.main-content {
  flex: 1;
  max-width: 1200px;
  width: 100%;
  margin: 0 auto;
  padding: 2rem;
}

/* Header */
.header {
  background-color: var(--color-primary);
  color: white;
  padding: 1rem 2rem;
}

.header-container {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.nav {
  display: flex;
  gap: 1.5rem;
}

.nav-link {
  color: white;
  text-decoration: none;
  font-weight: 500;
}

.nav-link:hover {
  text-decoration: underline;
}

/* Buttons */
.btn {
  padding: 0.5rem 1rem;
  border: none;
  border-radius: 4px;
  font-size: 1rem;
  cursor: pointer;
  transition: background-color 0.2s;
}

.btn-primary {
  background-color: var(--color-primary);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background-color: var(--color-primary-dark);
}

.btn-secondary {
  background-color: var(--color-secondary);
  color: white;
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Cards */
.card {
  background: white;
  border-radius: 8px;
  padding: 1.5rem;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

/* Forms */
.form-group {
  margin-bottom: 1rem;
}

.form-group label {
  display: block;
  margin-bottom: 0.5rem;
  font-weight: 500;
}

.form-control {
  width: 100%;
  padding: 0.5rem;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  font-size: 1rem;
}

/* Alerts */
.alert {
  padding: 1rem;
  border-radius: 4px;
  margin-bottom: 1rem;
}

.alert-success {
  background-color: #d4edda;
  color: #155724;
}

.alert-error {
  background-color: #f8d7da;
  color: #721c24;
}

/* Loading */
.loading {
  text-align: center;
  padding: 2rem;
}

/* Responsive */
@media (max-width: 768px) {
  .header-container {
    flex-direction: column;
    gap: 1rem;
  }
  
  .nav {
    flex-direction: column;
    gap: 0.5rem;
  }
  
  .main-content {
    padding: 1rem;
  }
}
```

---

### 7.7.2 CSS Variables

**File**: `frontend/src/styles/variables.css`

```css
:root {
  /* Colors */
  --color-primary: #0066cc;
  --color-primary-dark: #0052a3;
  --color-secondary: #6c757d;
  --color-success: #28a745;
  --color-danger: #dc3545;
  --color-warning: #ffc107;
  --color-info: #17a2b8;
  
  /* Text */
  --color-text: #333333;
  --color-text-light: #666666;
  --color-text-muted: #999999;
  
  /* Background */
  --color-background: #f5f5f5;
  --color-background-light: #ffffff;
  
  /* Borders */
  --color-border: #dddddd;
  --color-border-light: #eeeeee;
  
  /* Spacing */
  --spacing-xs: 0.25rem;
  --spacing-sm: 0.5rem;
  --spacing-md: 1rem;
  --spacing-lg: 1.5rem;
  --spacing-xl: 2rem;
  
  /* Border radius */
  --radius-sm: 4px;
  --radius-md: 8px;
  --radius-lg: 12px;
  
  /* Shadows */
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.05);
  --shadow-md: 0 2px 4px rgba(0, 0, 0, 0.1);
  --shadow-lg: 0 4px 8px rgba(0, 0, 0, 0.15);
}
```

---

## 7.8 Build & Deployment

### 7.8.1 Environment Configuration

**Local Development** (`.env.development`):
```bash
REACT_APP_COGNITO_USER_POOL_ID=ap-southeast-2_XXXXXXXXX
REACT_APP_COGNITO_CLIENT_ID=1234567890abcdefghijk
REACT_APP_COGNITO_DOMAIN=skills-app-dev.auth.ap-southeast-2.amazoncognito.com
REACT_APP_AWS_REGION=ap-southeast-2
REACT_APP_API_BASE_URL=http://localhost:8000
```

**Production Template** (`.env.production.template`):
```bash
REACT_APP_COGNITO_USER_POOL_ID=${COGNITO_USER_POOL_ID}
REACT_APP_COGNITO_CLIENT_ID=${COGNITO_CLIENT_ID}
REACT_APP_COGNITO_DOMAIN=${COGNITO_DOMAIN}
REACT_APP_AWS_REGION=ap-southeast-2
REACT_APP_API_BASE_URL=/api
```

**Note**: Production values injected by GitHub Actions during build.

---

### 7.8.2 Build Process

**Build Command**:
```bash
npm run build
```

**Build Output**:
- Directory: `build/`
- Contents: Optimized static files (HTML, CSS, JS, assets)
- Deployment target: S3 frontend bucket

**Build Optimization**:
- Code splitting (React.lazy)
- Minification
- Tree shaking
- Asset compression

---

### 7.8.3 Dockerfile (Optional)

**File**: `frontend/Dockerfile`

**Note**: Frontend is deployed to S3, not containerized. Dockerfile provided for local testing only.

```dockerfile
# Build stage
FROM node:18-alpine AS builder

WORKDIR /app

# Install dependencies
COPY package*.json ./
RUN npm ci

# Copy source
COPY . .

# Build
ARG REACT_APP_API_BASE_URL=/api
ARG REACT_APP_COGNITO_USER_POOL_ID
ARG REACT_APP_COGNITO_CLIENT_ID
ARG REACT_APP_COGNITO_DOMAIN
ARG REACT_APP_AWS_REGION=ap-southeast-2

RUN npm run build

# Serve stage
FROM nginx:alpine

COPY --from=builder /app/build /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
```

**nginx.conf** (for Docker):
```nginx
server {
    listen 80;
    server_name localhost;
    
    root /usr/share/nginx/html;
    index index.html;
    
    location / {
        try_files $uri $uri/ /index.html;
    }
    
    location /api {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

### 7.8.4 S3 Deployment

**Deployment via GitHub Actions** (automated):

```bash
# Build with production config
npm run build

# Sync to S3 bucket
aws s3 sync build/ s3://${FRONTEND_BUCKET}/ \
  --delete \
  --cache-control "max-age=31536000,public" \
  --exclude "index.html" \
  --exclude "*.map"

# Upload index.html separately with no-cache
aws s3 cp build/index.html s3://${FRONTEND_BUCKET}/index.html \
  --cache-control "no-cache,no-store,must-revalidate"

# Invalidate CloudFront cache
aws cloudfront create-invalidation \
  --distribution-id ${CLOUDFRONT_DISTRIBUTION_ID} \
  --paths "/*"
```

**Cache Control Strategy**:
- **Static assets** (JS, CSS, images): 1 year cache (`max-age=31536000`)
- **index.html**: No cache (`no-cache`) - ensures users always get latest app version
- **CloudFront invalidation**: Clear CDN cache after deployment

---

## 7.9 Testing

### 7.9.1 Unit Tests

**File**: `frontend/src/components/auth/__tests__/LoginPage.test.tsx`

**Example**:

```typescript
import { render, screen, fireEvent } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import LoginPage from '../LoginPage';
import { AuthProvider } from '../../../hooks/useAuth';

test('renders login button', () => {
  render(
    <BrowserRouter>
      <AuthProvider>
        <LoginPage />
      </AuthProvider>
    </BrowserRouter>
  );
  
  const loginButton = screen.getByRole('button', { name: /login with azure ad/i });
  expect(loginButton).toBeInTheDocument();
});
```

**Run Tests**:
```bash
npm test
```

---

### 7.9.2 Integration Tests

**Test Scenarios**:
1. Login flow (redirect to Cognito)
2. Protected route access
3. API integration with mock server
4. Search functionality
5. Skills selection and save

---

## 7.10 Acceptance Criteria Summary

**Frontend Application**:
- ✅ Unified React SPA with TypeScript
- ✅ React Router with protected routes
- ✅ Cognito authentication with Azure AD
- ✅ API client with JWT token management
- ✅ Skill selector ported from vanilla JS
- ✅ Enhanced search with score breakdown
- ✅ Profile page with skill management
- ✅ Admin dashboard for privileged users
- ✅ Responsive design
- ✅ CloudFront deployment with proper caching

---

[← Back to Backend Application Implementation](./06-backend-application-implementation.md) | [Next: CI/CD Pipeline Setup →](./08-cicd-pipeline-setup.md)
