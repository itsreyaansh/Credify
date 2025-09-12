'use client';

import { useState, useEffect } from 'react';
import { useSession } from 'next-auth/react';
import { useRouter } from 'next/navigation';
import { 
  Award, 
  Shield, 
  TrendingUp, 
  Users, 
  Clock, 
  CheckCircle,
  AlertTriangle,
  FileText,
  Plus,
  Search,
  Filter
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import Header from '@/components/layout/header';
import Footer from '@/components/layout/footer';
import { Certificate, DashboardStats, PaginatedResponse } from '@/types';
import { certificateService } from '@/services/certificates';
import { formatDate, formatRelativeTime } from '@/lib/utils';
import toast from 'react-hot-toast';

export default function DashboardPage() {
  const { data: session, status } = useSession();
  const router = useRouter();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [certificates, setCertificates] = useState<PaginatedResponse<Certificate> | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');

  // Redirect if not authenticated
  useEffect(() => {
    if (status === 'loading') return;
    if (!session) {
      router.push('/auth/login');
      return;
    }
  }, [session, status, router]);

  // Load dashboard data
  useEffect(() => {
    if (!session) return;

    const loadDashboardData = async () => {
      try {
        setIsLoading(true);
        
        // Load stats (mock data for now)
        const mockStats: DashboardStats = {
          total_certificates: 127,
          verified_certificates: 118,
          pending_verification: 5,
          fraud_detected: 4,
          active_users: 1248,
          verified_institutions: 89,
          recent_activity: [
            {
              id: '1',
              type: 'certificate_verified',
              description: 'Certificate CERT-2024-001234 verified',
              timestamp: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
            },
            {
              id: '2',
              type: 'certificate_uploaded',
              description: 'New certificate uploaded by John Doe',
              timestamp: new Date(Date.now() - 1000 * 60 * 60 * 2).toISOString(),
            },
            {
              id: '3',
              type: 'fraud_detected',
              description: 'Potential fraud detected in certificate MIT-CS-2023-5678',
              timestamp: new Date(Date.now() - 1000 * 60 * 60 * 4).toISOString(),
            },
          ],
        };
        setStats(mockStats);

        // Load certificates
        const certificatesData = await certificateService.getCertificates({
          page: 1,
          limit: 10,
          query: searchQuery,
        });
        setCertificates(certificatesData);
        
      } catch (error: any) {
        toast.error('Failed to load dashboard data: ' + error.message);
      } finally {
        setIsLoading(false);
      }
    };

    loadDashboardData();
  }, [session, searchQuery]);

  if (status === 'loading' || isLoading) {
    return (
      <>
        <Header />
        <main className="min-h-screen bg-gray-50">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
            <div className="animate-pulse">
              <div className="h-8 bg-gray-200 rounded w-1/4 mb-8"></div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                {[...Array(4)].map((_, i) => (
                  <div key={i} className="h-32 bg-gray-200 rounded"></div>
                ))}
              </div>
              <div className="grid lg:grid-cols-3 gap-8">
                <div className="lg:col-span-2 h-96 bg-gray-200 rounded"></div>
                <div className="h-96 bg-gray-200 rounded"></div>
              </div>
            </div>
          </div>
        </main>
      </>
    );
  }

  if (!session) {
    return null;
  }

  const getActivityIcon = (type: string) => {
    switch (type) {
      case 'certificate_verified':
        return <CheckCircle className="h-4 w-4 text-credify-green" />;
      case 'certificate_uploaded':
        return <FileText className="h-4 w-4 text-credify-blue" />;
      case 'fraud_detected':
        return <AlertTriangle className="h-4 w-4 text-credify-red" />;
      default:
        return <Clock className="h-4 w-4 text-gray-400" />;
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'verified':
        return <Badge variant="verified">Verified</Badge>;
      case 'pending':
        return <Badge variant="pending">Pending</Badge>;
      case 'invalid':
        return <Badge variant="invalid">Invalid</Badge>;
      case 'fraud_detected':
        return <Badge variant="fraud">Fraud Detected</Badge>;
      default:
        return <Badge>{status}</Badge>;
    }
  };

  return (
    <>
      <Header />
      <main className="min-h-screen bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {/* Welcome Section */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-900">
              Welcome back, {session.user?.name}!
            </h1>
            <p className="text-gray-600 mt-2">
              Here's what's happening with your certificates today.
            </p>
          </div>

          {/* Stats Cards */}
          {stats && (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-gray-600">Total Certificates</p>
                      <p className="text-3xl font-bold text-gray-900">{stats.total_certificates}</p>
                    </div>
                    <Award className="h-12 w-12 text-credify-blue" />
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-gray-600">Verified</p>
                      <p className="text-3xl font-bold text-credify-green">{stats.verified_certificates}</p>
                    </div>
                    <CheckCircle className="h-12 w-12 text-credify-green" />
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-gray-600">Pending</p>
                      <p className="text-3xl font-bold text-credify-orange">{stats.pending_verification}</p>
                    </div>
                    <Clock className="h-12 w-12 text-credify-orange" />
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-gray-600">Fraud Detected</p>
                      <p className="text-3xl font-bold text-credify-red">{stats.fraud_detected}</p>
                    </div>
                    <Shield className="h-12 w-12 text-credify-red" />
                  </div>
                </CardContent>
              </Card>
            </div>
          )}

          <div className="grid lg:grid-cols-3 gap-8">
            {/* Certificates List */}
            <div className="lg:col-span-2">
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle>Your Certificates</CardTitle>
                      <CardDescription>Manage and track your certificates</CardDescription>
                    </div>
                    <Button>
                      <Plus className="h-4 w-4 mr-2" />
                      Add Certificate
                    </Button>
                  </div>
                  
                  {/* Search and Filter */}
                  <div className="flex gap-4 mt-4">
                    <div className="flex-1 relative">
                      <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                      <Input
                        placeholder="Search certificates..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="pl-10"
                      />
                    </div>
                    <Button variant="outline" size="sm">
                      <Filter className="h-4 w-4 mr-2" />
                      Filter
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  {certificates?.data.length === 0 ? (
                    <div className="text-center py-8">
                      <FileText className="h-12 w-12 text-gray-300 mx-auto mb-4" />
                      <h3 className="text-lg font-medium text-gray-900 mb-2">No certificates found</h3>
                      <p className="text-gray-600 mb-4">Get started by adding your first certificate.</p>
                      <Button>
                        <Plus className="h-4 w-4 mr-2" />
                        Add Certificate
                      </Button>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {certificates?.data.map((cert) => (
                        <div
                          key={cert.id}
                          className="p-4 border rounded-lg hover:bg-gray-50 transition-colors cursor-pointer"
                          onClick={() => router.push(`/certificates/${cert.id}`)}
                        >
                          <div className="flex items-start justify-between">
                            <div className="flex-1">
                              <div className="flex items-center gap-2 mb-2">
                                <h3 className="font-medium text-gray-900">{cert.certificate_number}</h3>
                                {getStatusBadge(cert.verification_status)}
                              </div>
                              <p className="text-sm text-gray-600 mb-1">{cert.course_name}</p>
                              <p className="text-sm text-gray-500">{cert.institution_name}</p>
                              <p className="text-xs text-gray-500 mt-2">
                                Issued: {formatDate(cert.issue_date)}
                              </p>
                            </div>
                            <div className="ml-4">
                              <Award className="h-8 w-8 text-credify-blue" />
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>

            {/* Recent Activity */}
            <div>
              <Card>
                <CardHeader>
                  <CardTitle>Recent Activity</CardTitle>
                  <CardDescription>Latest updates and notifications</CardDescription>
                </CardHeader>
                <CardContent>
                  {stats?.recent_activity.length === 0 ? (
                    <p className="text-gray-600 text-sm">No recent activity</p>
                  ) : (
                    <div className="space-y-4">
                      {stats?.recent_activity.map((activity) => (
                        <div key={activity.id} className="flex items-start gap-3">
                          {getActivityIcon(activity.type)}
                          <div className="flex-1 min-w-0">
                            <p className="text-sm text-gray-900">{activity.description}</p>
                            <p className="text-xs text-gray-500 mt-1">
                              {formatRelativeTime(activity.timestamp)}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Quick Actions */}
              <Card className="mt-6">
                <CardHeader>
                  <CardTitle>Quick Actions</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  <Button className="w-full" variant="outline" onClick={() => router.push('/verify')}>
                    <Search className="h-4 w-4 mr-2" />
                    Verify Certificate
                  </Button>
                  <Button className="w-full" variant="outline" onClick={() => router.push('/certificates/upload')}>
                    <Plus className="h-4 w-4 mr-2" />
                    Upload Certificate
                  </Button>
                  {session.user?.role === 'admin' && (
                    <Button className="w-full" variant="outline" onClick={() => router.push('/admin')}>
                      <Shield className="h-4 w-4 mr-2" />
                      Admin Panel
                    </Button>
                  )}
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      </main>
      <Footer />
    </>
  );
}
