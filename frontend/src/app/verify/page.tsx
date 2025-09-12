'use client';

import { useState } from 'react';
import { Search, FileText, CheckCircle, AlertTriangle, XCircle, Upload, Eye } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import Header from '@/components/layout/header';
import Footer from '@/components/layout/footer';
import { certificateService } from '@/services/certificates';
import { CertificateVerifyResponse } from '@/types';
import { formatDate } from '@/lib/utils';
import toast from 'react-hot-toast';

export default function VerifyPage() {
  const [certificateNumber, setCertificateNumber] = useState('');
  const [verificationResult, setVerificationResult] = useState<CertificateVerifyResponse | null>(null);
  const [isVerifying, setIsVerifying] = useState(false);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [isOcrProcessing, setIsOcrProcessing] = useState(false);

  const handleVerification = async () => {
    if (!certificateNumber.trim()) {
      toast.error('Please enter a certificate number');
      return;
    }

    setIsVerifying(true);

    try {
      const result = await certificateService.publicVerifyCertificate(certificateNumber.trim());
      setVerificationResult(result);
      
      if (result.is_valid) {
        toast.success('Certificate verified successfully!');
      } else {
        toast.error('Certificate verification failed');
      }
    } catch (error: any) {
      toast.error(error.message || 'Failed to verify certificate');
      setVerificationResult(null);
    } finally {
      setIsVerifying(false);
    }
  };

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    if (!file.type.startsWith('image/')) {
      toast.error('Please upload an image file');
      return;
    }

    setUploadFile(file);
    setIsOcrProcessing(true);

    try {
      const ocrResult = await certificateService.extractTextFromImage(file);
      
      // Try to extract certificate number from OCR text
      const certNumberMatch = ocrResult.extracted_text.match(/(?:certificate|cert|id|number)[\s:]*([A-Z0-9-]+)/i);
      
      if (certNumberMatch && certNumberMatch[1]) {
        setCertificateNumber(certNumberMatch[1]);
        toast.success('Certificate number extracted from image!');
      } else {
        toast.warning('Could not extract certificate number automatically');
      }
    } catch (error: any) {
      toast.error('Failed to process image: ' + error.message);
    } finally {
      setIsOcrProcessing(false);
    }
  };

  const getStatusIcon = () => {
    if (!verificationResult) return null;

    switch (verificationResult.verification_status) {
      case 'verified':
        return <CheckCircle className="h-12 w-12 text-credify-green" />;
      case 'pending':
        return <AlertTriangle className="h-12 w-12 text-credify-orange" />;
      case 'invalid':
      case 'fraud_detected':
        return <XCircle className="h-12 w-12 text-credify-red" />;
      default:
        return <FileText className="h-12 w-12 text-gray-400" />;
    }
  };

  const getStatusColor = () => {
    if (!verificationResult) return 'default';

    switch (verificationResult.verification_status) {
      case 'verified':
        return 'verified';
      case 'pending':
        return 'pending';
      case 'invalid':
      case 'fraud_detected':
        return 'invalid';
      default:
        return 'default';
    }
  };

  return (
    <>
      <Header />
      <main className="min-h-screen bg-gray-50">
        {/* Hero Section */}
        <section className="bg-gradient-to-br from-credify-blue via-credify-blue-light to-credify-green text-white py-16">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="text-center">
              <h1 className="text-4xl md:text-5xl font-bold mb-4">
                Verify Certificates
              </h1>
              <p className="text-xl mb-8 opacity-90">
                Instantly verify the authenticity of educational certificates using our secure platform
              </p>
            </div>
          </div>
        </section>

        {/* Main Content */}
        <section className="py-12">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="grid lg:grid-cols-2 gap-8">
              {/* Verification Form */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <Search className="h-5 w-5 mr-2" />
                    Certificate Verification
                  </CardTitle>
                  <CardDescription>
                    Enter the certificate number to verify its authenticity
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="certificate-number">Certificate Number</Label>
                    <div className="flex gap-2">
                      <Input
                        id="certificate-number"
                        type="text"
                        placeholder="Enter certificate number (e.g., CERT-2024-001234)"
                        value={certificateNumber}
                        onChange={(e) => setCertificateNumber(e.target.value)}
                        onKeyPress={(e) => e.key === 'Enter' && handleVerification()}
                        className="flex-1"
                      />
                      <Button 
                        onClick={handleVerification}
                        disabled={isVerifying || !certificateNumber.trim()}
                        className="px-8"
                      >
                        {isVerifying ? (
                          <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent" />
                        ) : (
                          <>
                            <Search className="h-4 w-4 mr-2" />
                            Verify
                          </>
                        )}
                      </Button>
                    </div>
                  </div>

                  <div className="relative">
                    <div className="absolute inset-0 flex items-center">
                      <span className="w-full border-t" />
                    </div>
                    <div className="relative flex justify-center text-xs uppercase">
                      <span className="bg-background px-2 text-muted-foreground">
                        Or upload certificate image
                      </span>
                    </div>
                  </div>

                  {/* File Upload */}
                  <div className="space-y-2">
                    <Label htmlFor="certificate-image">Upload Certificate Image</Label>
                    <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-credify-blue transition-colors">
                      <input
                        id="certificate-image"
                        type="file"
                        accept="image/*"
                        onChange={handleFileUpload}
                        className="hidden"
                      />
                      <label 
                        htmlFor="certificate-image" 
                        className="cursor-pointer flex flex-col items-center"
                      >
                        <Upload className="h-8 w-8 text-gray-400 mb-2" />
                        <span className="text-sm font-medium text-gray-600">
                          {uploadFile ? uploadFile.name : 'Click to upload or drag and drop'}
                        </span>
                        <span className="text-xs text-gray-500">
                          PNG, JPG, GIF up to 10MB
                        </span>
                      </label>
                    </div>
                    {isOcrProcessing && (
                      <div className="text-center text-sm text-gray-600">
                        <div className="animate-spin rounded-full h-4 w-4 border-2 border-credify-blue border-t-transparent mx-auto mb-1" />
                        Processing image...
                      </div>
                    )}
                  </div>

                  {/* Sample Certificate Numbers */}
                  <div className="mt-6 p-4 bg-blue-50 rounded-lg">
                    <h3 className="text-sm font-medium text-gray-700 mb-2">Try with sample certificate numbers:</h3>
                    <div className="flex flex-wrap gap-2">
                      {['CERT-2024-001234', 'MIT-CS-2023-5678', 'STANFORD-ENG-2024-9999'].map((sampleNumber) => (
                        <button
                          key={sampleNumber}
                          onClick={() => setCertificateNumber(sampleNumber)}
                          className="text-xs bg-white px-3 py-1 rounded border hover:bg-gray-50 transition-colors"
                        >
                          {sampleNumber}
                        </button>
                      ))}
                    </div>
                  </div>
                </CardContent>
              </Card>

              {/* Verification Result */}
              {verificationResult ? (
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center">
                      {getStatusIcon()}
                      <span className="ml-3">Verification Result</span>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="text-center mb-4">
                      <Badge variant={getStatusColor() as any} className="text-lg px-4 py-2">
                        {verificationResult.is_valid ? 'VERIFIED' : 'INVALID'}
                      </Badge>
                      <p className="mt-2 text-sm text-gray-600">
                        {verificationResult.message}
                      </p>
                    </div>

                    {verificationResult.certificate && (
                      <div className="space-y-3 border-t pt-4">
                        <h4 className="font-semibold text-gray-900">Certificate Details</h4>
                        
                        <div className="grid grid-cols-1 gap-3">
                          <div>
                            <span className="text-sm text-gray-500">Student Name</span>
                            <p className="font-medium">{verificationResult.certificate.student_name}</p>
                          </div>
                          
                          <div>
                            <span className="text-sm text-gray-500">Course/Program</span>
                            <p className="font-medium">{verificationResult.certificate.course_name}</p>
                          </div>
                          
                          <div>
                            <span className="text-sm text-gray-500">Institution</span>
                            <p className="font-medium">{verificationResult.certificate.institution_name}</p>
                          </div>
                          
                          <div>
                            <span className="text-sm text-gray-500">Issue Date</span>
                            <p className="font-medium">{formatDate(verificationResult.certificate.issue_date)}</p>
                          </div>
                          
                          {verificationResult.certificate.completion_date && (
                            <div>
                              <span className="text-sm text-gray-500">Completion Date</span>
                              <p className="font-medium">{formatDate(verificationResult.certificate.completion_date)}</p>
                            </div>
                          )}
                        </div>

                        {verificationResult.verification_details && (
                          <div className="mt-4 p-3 bg-gray-50 rounded-lg">
                            <h5 className="text-sm font-medium text-gray-700 mb-2">Verification Details</h5>
                            <div className="text-xs text-gray-600 space-y-1">
                              <p>Verified: {formatDate(verificationResult.verification_details.verified_at)}</p>
                              <p>Method: {verificationResult.verification_details.verification_method}</p>
                              {verificationResult.verification_details.confidence_score && (
                                <p>Confidence: {verificationResult.verification_details.confidence_score}%</p>
                              )}
                            </div>
                          </div>
                        )}

                        {verificationResult.certificate.file_url && (
                          <Button className="w-full" variant="outline">
                            <Eye className="h-4 w-4 mr-2" />
                            View Original Certificate
                          </Button>
                        )}
                      </div>
                    )}
                  </CardContent>
                </Card>
              ) : (
                <Card className="flex items-center justify-center h-96">
                  <CardContent className="text-center">
                    <FileText className="h-24 w-24 text-gray-300 mx-auto mb-4" />
                    <h3 className="text-lg font-medium text-gray-900 mb-2">
                      No Certificate Verified Yet
                    </h3>
                    <p className="text-gray-600">
                      Enter a certificate number or upload an image to get started
                    </p>
                  </CardContent>
                </Card>
              )}
            </div>

            {/* Trust Indicators */}
            <div className="mt-12 text-center">
              <h2 className="text-2xl font-bold text-gray-900 mb-8">Trusted by Leading Institutions</h2>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-8 items-center justify-items-center opacity-60">
                {['MIT', 'Stanford', 'Harvard', 'Oxford'].map((institution) => (
                  <div key={institution} className="text-gray-400 font-bold text-xl">
                    {institution}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
