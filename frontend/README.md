# Credify Frontend

A modern, responsive frontend for the Credify certificate verification platform built with Next.js 14, TypeScript, and Tailwind CSS.

## Features

- **🔐 Authentication** - NextAuth.js integration with JWT
- **📱 Responsive Design** - Mobile-first approach with Tailwind CSS
- **🎨 Modern UI** - Custom components with Radix UI primitives
- **🌙 Dark Mode** - Theme switching with next-themes
- **⚡ Performance** - Optimized with Next.js 14 app router
- **🔍 Certificate Verification** - Real-time certificate validation
- **📊 Dashboard** - User dashboard with analytics
- **🤖 AI Integration** - OCR and fraud detection features
- **🔔 Notifications** - Toast notifications with react-hot-toast
- **📝 Forms** - Type-safe forms with react-hook-form

## Tech Stack

- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS + CSS Variables
- **Components**: Radix UI Primitives
- **Authentication**: NextAuth.js
- **State Management**: React Hooks + Context
- **HTTP Client**: Axios
- **Forms**: React Hook Form
- **Icons**: Lucide React
- **Animations**: Framer Motion
- **Notifications**: React Hot Toast

## Project Structure

```
frontend/
├── src/
│   ├── app/                  # Next.js 14 app router
│   │   ├── auth/            # Authentication pages
│   │   ├── dashboard/       # User dashboard
│   │   ├── verify/          # Certificate verification
│   │   ├── admin/           # Admin panel
│   │   └── api/             # API routes (NextAuth)
│   ├── components/          # Reusable components
│   │   ├── ui/              # Base UI components
│   │   ├── layout/          # Layout components
│   │   ├── forms/           # Form components
│   │   └── providers/       # Context providers
│   ├── lib/                 # Utility functions
│   ├── services/            # API service layer
│   ├── types/               # TypeScript definitions
│   ├── hooks/               # Custom React hooks
│   └── styles/              # Global styles
├── public/                  # Static assets
└── package.json
```

## Getting Started

### Prerequisites

- Node.js 18+ 
- npm or yarn
- Backend API running on port 8000

### Installation

1. **Install dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Setup environment variables**
   ```bash
   cp .env.example .env.local
   ```
   
   Update the following variables:
   ```env
   NEXT_PUBLIC_API_URL="http://localhost:8000"
   NEXTAUTH_URL="http://localhost:3000"
   NEXTAUTH_SECRET="your-secret-key"
   ```

3. **Start development server**
   ```bash
   npm run dev
   ```

4. **Open your browser**
   ```
   http://localhost:3000
   ```

## Available Scripts

```bash
# Development
npm run dev          # Start development server
npm run build        # Build for production
npm run start        # Start production server
npm run lint         # Run ESLint
npm run type-check   # Run TypeScript check
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `NEXT_PUBLIC_API_URL` | Backend API URL | `http://localhost:8000` |
| `NEXTAUTH_URL` | Frontend URL | `http://localhost:3000` |
| `NEXTAUTH_SECRET` | JWT secret for NextAuth | Required |
| `NEXT_PUBLIC_APP_NAME` | Application name | `Credify` |

## Authentication

The frontend uses NextAuth.js with a custom credentials provider that integrates with the backend API.

### Login Flow
1. User enters credentials on `/auth/login`
2. NextAuth sends request to backend `/api/auth/login`
3. Backend validates credentials and returns JWT
4. NextAuth stores JWT in secure HTTP-only cookie
5. Subsequent requests include JWT for authentication

### Protected Routes
- `/dashboard` - User dashboard
- `/admin` - Admin panel (admin role only)
- `/certificates/*` - Certificate management

## API Integration

The frontend communicates with the backend through a service layer located in `src/services/`.

### API Client
- **Base client**: `src/services/api.ts`
- **Authentication**: `src/services/auth.ts`
- **Certificates**: `src/services/certificates.ts`

### Request Interceptors
- Automatic JWT token injection
- Token refresh handling
- Error handling and retry logic

## UI Components

### Base Components (`src/components/ui/`)
- Button, Input, Card, Badge
- Select, Label, DropdownMenu
- Built on Radix UI primitives

### Layout Components (`src/components/layout/`)
- Header with navigation and user menu
- Footer with links and contact info
- Responsive mobile navigation

### Theme System
- CSS variables for consistent theming
- Custom Credify brand colors
- Dark mode support
- Status-specific color schemes

## Key Features

### Certificate Verification
- Public verification without authentication
- OCR text extraction from certificate images
- Real-time verification results
- Detailed certificate information display

### User Dashboard
- Personal certificate management
- Verification statistics
- Recent activity feed
- Quick action buttons

### Admin Panel
- User and organization management
- System analytics and reporting
- Fraud detection monitoring
- Administrative tools

## Development Guidelines

### Code Style
- TypeScript strict mode
- ESLint + Prettier configuration
- Consistent import ordering
- Component-first architecture

### State Management
- React hooks for local state
- Context providers for global state
- Server state with SWR/React Query patterns
- Form state with react-hook-form

### Performance
- Image optimization with Next.js Image
- Code splitting with dynamic imports
- API request caching and deduplication
- Optimized bundle size

## Deployment

### Production Build
```bash
npm run build
npm run start
```

### Environment Setup
1. Set production environment variables
2. Configure domain and SSL
3. Set up CDN for static assets
4. Configure monitoring and analytics

### Deployment Platforms
- **Vercel** (Recommended for Next.js)
- **Netlify**
- **AWS Amplify**
- **Docker** containers

## Security

### Authentication Security
- HTTP-only cookies for JWT storage
- CSRF protection with NextAuth
- Secure session management
- Automatic token refresh

### Content Security
- Input validation and sanitization
- XSS protection with React
- HTTPS enforcement
- Security headers configuration

## Browser Support

- **Modern browsers**: Chrome 90+, Firefox 88+, Safari 14+
- **Mobile**: iOS Safari, Chrome Mobile
- **Progressive enhancement** for older browsers

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.
