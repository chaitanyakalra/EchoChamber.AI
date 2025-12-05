import { useState, useEffect } from "react";
import "@/App.css";
import { Button } from "./components/ui/button";
import { Input } from "./components/ui/input";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "./components/ui/card";
import { Badge } from "./components/ui/badge";
import { Separator } from "./components/ui/separator";
import { Progress } from "./components/ui/progress";
import { Toaster } from "./components/ui/sonner";
import { toast } from "sonner";
import { Loader2, Download, PlayCircle, BarChart3, TrendingUp, AlertTriangle } from "lucide-react";
import axios from "axios";
import { useNavigate } from "react-router-dom";
// import dotenv from "dotenv";
// dotenv.config();

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || "http://localhost:8000";
const API = `${BACKEND_URL}/api`;

function App() {
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [pollingInterval, setPollingInterval] = useState(null);

  const startAnalysis = async () => {
    if (!youtubeUrl.trim()) {
      toast.error("Please enter a YouTube URL");
      return;
    }

    setIsAnalyzing(true);
    setAnalysis(null);

    try {
      const response = await axios.post(`${API}/analyze`, {
        youtube_url: youtubeUrl
      });

      const analysisId = response.data.id;
      toast.success("Analysis started! Processing comments...");

      // Start polling for results
      const interval = setInterval(async () => {
        try {
          const result = await axios.get(`${API}/analysis/${analysisId}`);
          
          if (result.data.status === "completed") {
            setAnalysis(result.data);
            setIsAnalyzing(false);
            clearInterval(interval);
            toast.success("Analysis completed!");
          } else if (result.data.status === "failed") {
            setIsAnalyzing(false);
            clearInterval(interval);
            toast.error("Analysis failed. Please try again.");
          }
        } catch (error) {
          console.error("Polling error:", error);
        }
      }, 2000);

      setPollingInterval(interval);

    } catch (error) {
      setIsAnalyzing(false);
      toast.error(error.response?.data?.detail || "Failed to start analysis");
    }
  };

  const downloadReport = async () => {
    if (!analysis) return;

    try {
      const response = await axios.get(`${API}/download/${analysis.id}`, {
        responseType: 'blob'
      });

      const blob = new Blob([response.data], { type: 'application/json' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `echochamber_analysis_${analysis.id}.json`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      toast.success("Report downloaded successfully!");
    } catch (error) {
      toast.error("Failed to download report");
    }
  };

  useEffect(() => {
    return () => {
      if (pollingInterval) {
        clearInterval(pollingInterval);
      }
    };
  }, [pollingInterval]);

  const getEchoScoreColor = (score) => {
    if (score < 0.3) return "text-green-600";
    if (score < 0.6) return "text-yellow-600";
    return "text-red-600";
  };

  const getEchoScoreDescription = (score) => {
    if (score < 0.3) return "Low echo chamber behavior";
    if (score < 0.6) return "Moderate echo chamber behavior";
    return "High echo chamber behavior";
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-8 max-w-4xl">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="flex items-center justify-center gap-3 mb-4">
            <div className="p-3 bg-indigo-600 rounded-full">
              <BarChart3 className="h-8 w-8 text-white" />
            </div>
            <h1 className="text-4xl font-bold bg-gradient-to-r from-indigo-600 to-purple-600 bg-clip-text text-transparent">
              EchoChamber.AI
            </h1>
          </div>
          <p className="text-lg text-gray-600 max-w-2xl mx-auto">
            Analyze YouTube video comments for polarization, echo chambers, and ideological clustering using advanced NLP
          </p>
          {/* <p className="text-sm text-amber-600 bg-amber-50 px-4 py-2 rounded-lg mt-4 max-w-md mx-auto">
            🚀 Demo Mode: Analyzes 20 comments (Gemini free tier rate limits)
          </p> */}
        </div>

        {/* Input Section */}
        <Card className="mb-8 shadow-lg border-0 bg-white/80 backdrop-blur-sm">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <PlayCircle className="h-5 w-5 text-indigo-600" />
              YouTube Video Analysis
            </CardTitle>
            <CardDescription>
              Enter a YouTube video URL to analyze comments for echo chamber behavior and polarization patterns
              <br />
              {/* <span className="text-amber-600 font-medium">Demo Mode: Analyzes 20 comments due to Gemini API rate limits</span> */}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex gap-3">
              <Input
                data-testid="youtube-url-input"
                placeholder="https://www.youtube.com/watch?v=..."
                value={youtubeUrl}
                onChange={(e) => setYoutubeUrl(e.target.value)}
                className="flex-1 h-11"
                disabled={isAnalyzing}
              />
              <Button
                data-testid="analyze-button"
                onClick={startAnalysis}
                disabled={isAnalyzing || !youtubeUrl.trim()}
                className="px-8 h-11 bg-indigo-600 hover:bg-indigo-700"
              >
                {isAnalyzing ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Analyzing...
                  </>
                ) : (
                  "Analyze"
                )}
              </Button>
            </div>
            
            {isAnalyzing && (
              <div className="space-y-2">
                <div className="flex items-center gap-2 text-sm text-gray-600">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Processing comments and running NLP analysis...
                </div>
                <Progress value={33} className="h-2" />
              </div>
            )}
          </CardContent>
        </Card>

        {/* Results Section */}
        {analysis && (
          <div className="space-y-6">
            {/* Summary Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Card className="shadow-lg border-0 bg-white/80 backdrop-blur-sm">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-medium text-gray-600">Echo Score</p>
                      <p className={`text-3xl font-bold ${getEchoScoreColor(analysis.echo_score)}`}>
                        {(analysis.echo_score * 100).toFixed(1)}%
                      </p>
                      <p className="text-xs text-gray-500 mt-1">
                        {getEchoScoreDescription(analysis.echo_score)}
                      </p>
                    </div>
                    <TrendingUp className={`h-8 w-8 ${getEchoScoreColor(analysis.echo_score)}`} />
                  </div>
                </CardContent>
              </Card>

              <Card className="shadow-lg border-0 bg-white/80 backdrop-blur-sm">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-medium text-gray-600">Dominant Stance</p>
                      <p className="text-2xl font-bold text-gray-900 capitalize">
                        {analysis.dominant_stance}
                      </p>
                      <Badge variant="secondary" className="mt-2">
                        {analysis.analyzed_comments} comments analyzed
                      </Badge>
                    </div>
                    <BarChart3 className="h-8 w-8 text-indigo-600" />
                  </div>
                </CardContent>
              </Card>

              <Card className="shadow-lg border-0 bg-white/80 backdrop-blur-sm">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-medium text-gray-600">Average Toxicity</p>
                      <p className={`text-3xl font-bold ${analysis.average_toxicity > 0.5 ? 'text-red-600' : 'text-green-600'}`}>
                        {(analysis.average_toxicity * 100).toFixed(1)}%
                      </p>
                      <p className="text-xs text-gray-500 mt-1">
                        {analysis.average_toxicity > 0.5 ? 'High toxicity' : 'Low toxicity'}
                      </p>
                    </div>
                    <AlertTriangle className={`h-8 w-8 ${analysis.average_toxicity > 0.5 ? 'text-red-600' : 'text-green-600'}`} />
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Video Info & Detailed Results */}
            <Card className="shadow-lg border-0 bg-white/80 backdrop-blur-sm">
              <CardHeader>
                <CardTitle className="text-xl">Analysis Results</CardTitle>
                <CardDescription className="text-base">
                  <strong>{analysis.video_title}</strong>
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-6">
                {/* Distributions */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <div>
                    <h4 className="font-semibold mb-3 text-gray-700">Sentiment Distribution</h4>
                    <div className="space-y-2">
                      {Object.entries(analysis.sentiment_distribution).map(([sentiment, count]) => (
                        <div key={sentiment} className="flex justify-between items-center">
                          <span className="capitalize text-sm">{sentiment}</span>
                          <div className="flex items-center gap-2">
                            <div className="w-20 bg-gray-200 rounded-full h-2">
                              <div 
                                className="bg-indigo-600 h-2 rounded-full" 
                                style={{width: `${(count / analysis.analyzed_comments) * 100}%`}}
                              ></div>
                            </div>
                            <span className="text-sm font-medium w-8">{count}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <h4 className="font-semibold mb-3 text-gray-700">Stance Distribution</h4>
                    <div className="space-y-2">
                      {Object.entries(analysis.stance_distribution).map(([stance, count]) => (
                        <div key={stance} className="flex justify-between items-center">
                          <span className="capitalize text-sm">{stance}</span>
                          <div className="flex items-center gap-2">
                            <div className="w-20 bg-gray-200 rounded-full h-2">
                              <div 
                                className="bg-purple-600 h-2 rounded-full" 
                                style={{width: `${(count / analysis.analyzed_comments) * 100}%`}}
                              ></div>
                            </div>
                            <span className="text-sm font-medium w-8">{count}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <h4 className="font-semibold mb-3 text-gray-700">Emotion Distribution</h4>
                    <div className="space-y-2">
                      {Object.entries(analysis.emotion_distribution).map(([emotion, count]) => (
                        <div key={emotion} className="flex justify-between items-center">
                          <span className="capitalize text-sm">{emotion}</span>
                          <div className="flex items-center gap-2">
                            <div className="w-20 bg-gray-200 rounded-full h-2">
                              <div 
                                className="bg-emerald-600 h-2 rounded-full" 
                                style={{width: `${(count / analysis.analyzed_comments) * 100}%`}}
                              ></div>
                            </div>
                            <span className="text-sm font-medium w-8">{count}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                <Separator />

                {/* Download Section */}
                <div className="flex justify-between items-center">
                  <div>
                    <h4 className="font-semibold text-gray-700">Download Report</h4>
                    <p className="text-sm text-gray-600">Get detailed analysis data in JSON format</p>
                  </div>
                  <Button 
                    data-testid="download-button"
                    onClick={downloadReport}
                    variant="outline" 
                    className="flex items-center gap-2"
                  >
                    <Download className="h-4 w-4" />
                    Download JSON
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
      <Toaster />
    </div>
  );
}

export default App;
