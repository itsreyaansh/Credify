'use client';

import { useState } from 'react';
import Link from 'next/link';
import { useSession } from 'next-auth/react';
import { Search, Shield, Users, Award, ArrowRight, CheckCircle, TrendingUp, Globe } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import Header from '@/components/layout/header';
import Footer from '@/components/layout/footer';
import { certificateService } from '@/services/certificates';
import { CertificateVerifyResponse } from '@/types';

export default function HomePage() {
  const { data: session } = useSession();
  const [certificateNumber, setCertificateNumber] = useState('');
  const [verificationResult, setVerificationResult] = useState<CertificateVerifyResponse | null>(null);
  const [isVerifying, setIsVerifying] = useState(false);
  const [error, setError] = useState('');

  const handleQuickVerification = async () => {
    if (!certificateNumber.trim()) return;

    setIsVerifying(true);
    setError('');
    setVerificationResult(null);

    try {
      const result = await certificateService.publicVerifyCertificate(certificateNumber.trim());
      setVerificationResult(result);
    } catch (err: any) {
      setError(err.message || 'Failed to verify certificate');
    } finally {
      setIsVerifying(false);
    }
  };

  const stats = [
    { label: 'Certificates Verified', value: '50,000+', icon: Award },
    { label: 'Educational Institutions', value: '500+', icon: Users },
    { label: 'Fraud Cases Detected', value: '1,200+', icon: Shield },
    { label: 'Countries Supported', value: '25+', icon: Globe },
  ];

  const features = [
    {
      title: 'Instant Verification',
      description: 'Verify certificates in seconds with our AI-powered system',
      icon: CheckCircle,
    },
    {
      title: 'Fraud Detection',
      description: 'Advanced AI algorithms detect fraudulent certificates automatically',
      icon: Shield,
    },
    {
      title: 'Global Database',
      description: 'Access to certificates from institutions worldwide',
      icon: Globe,
    },
    {
      title: 'Real-time Analytics',
      description: 'Track verification trends and fraud patterns',
      icon: TrendingUp,
    },
  ];

  return (
    <>
      <Header />
      <main>
        {/* Hero Section */}
        <section className="relative bg-gradient-to-br from-credify-blue via-credify-blue-light to-credify-green text-white py-20">
          <div className="absolute inset-0 bg-black/20"></div>
          <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="text-center">
              <h1 className="text-4xl md:text-6xl font-bold mb-6 animate-fade-in">
                Secure Certificate
                <span className="block text-yellow-300">Verification Platform</span>
              </h1>
              <p className="text-xl md:text-2xl mb-8 opacity-90 max-w-3xl mx-auto">
                Verify educational certificates instantly with AI-powered fraud detection
                and blockchain security.
              </p>
              
              {/* Quick Verification */}
              <div className="max-w-md mx-auto mb-12">
                <div className="flex gap-2">
                  <Input
                    type="text"
                    placeholder="Enter certificate number..."
                    value={certificateNumber}
                    onChange={(e) => setCertificateNumber(e.target.value)}
                    className="bg-white/10 border-white/20 text-white placeholder:text-white/70"
                    onKeyPress={(e) => e.key === 'Enter' && handleQuickVerification()}
                  />
                  <Button
                    onClick={handleQuickVerification}
                    disabled={isVerifying || !certificateNumber.trim()}
                    className="bg-white text-credify-blue hover:bg-white/90"
                  >
                    {isVerifying ? (
                      <div className="animate-spin rounded-full h-4 w-4 border-2 border-credify-blue border-t-transparent" />
                    ) : (
                      <Search className="h-4 w-4" />
                    )}
                  </Button>
                </div>
                
                {/* Verification Result */}
                {verificationResult && (
                  <Card className="mt-4 bg-white/10 border-white/20 backdrop-blur-sm">
                    <CardContent className="p-4">
                      <div className="flex items-center gap-2 mb-2">
                        <Badge 
                          variant={verificationResult.is_valid ? 'default' : 'destructive'}
                          className={verificationResult.is_valid ? 'bg-green-500' : 'bg-red-500'}
                        >
                          {verificationResult.is_valid ? 'Valid' : 'Invalid'}
                        </Badge>
                        <span className="text-white font-medium">
                          {verificationResult.certificate?.student_name || 'Certificate'}
                        </span>
                      </div>
                      <p className="text-white/80 text-sm">{verificationResult.message}</p>
                      {verificationResult.certificate && (
                        <p className="text-white/60 text-xs mt-1">
                          {verificationResult.certificate.institution_name} • {verificationResult.certificate.course_name}
                        </p>
                      )}
                    </CardContent>
                  </Card>
                )}
                
                {error && (
                  <Card className="mt-4 bg-red-500/20 border-red-400/30">
                    <CardContent className="p-4">
                      <p className="text-red-100 text-sm">{error}</p>
                    </CardContent>
                  </Card>
                )}
              </div>

              <div className="flex flex-col sm:flex-row gap-4 justify-center">
                {session ? (
                  <Button asChild size="lg" className="bg-white text-credify-blue hover:bg-white/90">
                    <Link href="/dashboard">
                      Go to Dashboard <ArrowRight className="ml-2 h-5 w-5" />
                    </Link>
                  </Button>
                ) : (
                  <>
                    <Button asChild size="lg" className="bg-white text-credify-blue hover:bg-white/90">
                      <Link href="/auth/register">
                        Get Started <ArrowRight className="ml-2 h-5 w-5" />
                      </Link>
                    </Button>
                    <Button asChild size="lg" variant="outline" className="border-white text-white hover:bg-white/10">
                      <Link href="/verify">
                        Verify Certificate
                      </Link>
                    </Button>
                  </>
                )}
              </div>
            </div>
          </div>
        </section>

        {/* Stats Section */}
        <section className="py-16 bg-gray-50">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-8">
              {stats.map((stat, index) => (
                <div key={index} className="text-center">
                  <div className="inline-flex items-center justify-center w-12 h-12 bg-credify-blue text-white rounded-lg mb-4">
                    <stat.icon className="h-6 w-6" />
                  </div>
                  <div className="text-3xl font-bold text-gray-900 mb-2">{stat.value}</div>
                  <div className="text-gray-600">{stat.label}</div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Features Section */}
        <section className="py-16">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="text-center mb-16">
              <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-4">
                Why Choose Credify?
              </h2>
              <p className="text-xl text-gray-600 max-w-3xl mx-auto">
                Our platform combines cutting-edge technology with robust security
                to provide the most reliable certificate verification solution.
              </p>
            </div>

            <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-8">
              {features.map((feature, index) => (
                <Card key={index} className="text-center hover:shadow-lg transition-shadow">
                  <CardHeader>
                    <div className="inline-flex items-center justify-center w-12 h-12 bg-credify-blue/10 text-credify-blue rounded-lg mx-auto mb-4">
                      <feature.icon className="h-6 w-6" />
                    </div>
                    <CardTitle className="text-xl mb-2">{feature.title}</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="text-gray-600">{feature.description}</p>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        </section>

        {/* CTA Section */}
        <section className="py-16 bg-credify-blue text-white">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
            <h2 className="text-3xl md:text-4xl font-bold mb-4">
              Ready to Get Started?
            </h2>
            <p className="text-xl opacity-90 mb-8 max-w-2xl mx-auto">
              Join thousands of institutions and employers who trust Credify
              for secure certificate verification.
            </p>
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Button asChild size="lg" className="bg-white text-credify-blue hover:bg-white/90">
                <Link href={session ? '/dashboard' : '/auth/register'}>
                  {session ? 'Go to Dashboard' : 'Create Account'}
                </Link>
              </Button>
              <Button asChild size="lg" variant="outline" className="border-white text-white hover:bg-white/10">
                <Link href="/contact">
                  Contact Sales
                </Link>
              </Button>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
