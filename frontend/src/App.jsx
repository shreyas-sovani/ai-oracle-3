import { useState } from 'react';
import axios from 'axios';
import './App.css'; // We will create this file next

// The API endpoint provided by our FastAPI server
const API_BASE_URL = "http://localhost:8080";

function App() {
  const [question, setQuestion] = useState("");
  const [personality, setPersonality] = useState("a cryptic soothsayer");
  const [isLoading, setIsLoading] = useState(false);
  const [prophecyData, setProphecyData] = useState(null);
  const [cid, setCid] = useState(null);
  const [error, setError] = useState("");

  const handleGetProphecy = async () => {
    if (!question) {
      setError("Please ask a question before seeking a prophecy.");
      return;
    }
    setIsLoading(true);
    setProphecyData(null);
    setCid(null);
    setError("");

    try {
      // Send POST request to our FastAPI backend
      const response = await axios.post(`${API_BASE_URL}/get-prophecy`, {
        question: question,
        personality: personality
      });
      setProphecyData(response.data);
    } catch (err) {
      console.error("Error fetching prophecy:", err);
      const errorMessage = err.response?.data?.detail || "Failed to get prophecy. Is the backend running?";
      setError(errorMessage);
    } finally {
      setIsLoading(false);
    }
  };

  const handleImmortalize = async () => {
    if (!prophecyData) return;
    setIsLoading(true);
    setError("");

    try {
      // Prepare the full data payload for storage
      const payload = {
          question: question,
          personality: personality,
          prophecy: prophecyData.prophecy,
          inputs: prophecyData.inputs
      };
      // Send POST request to the immortalize endpoint
      const response = await axios.post(`${API_BASE_URL}/immortalize`, payload);
      if (response.data.success && response.data.cid) {
        setCid(response.data.cid);
      } else {
        setError("Failed to immortalize prophecy on Filecoin.");
      }
    } catch (err) {
        console.error("Error immortalizing prophecy:", err);
        const errorMessage = err.response?.data?.detail || "Failed to immortalize prophecy.";
        setError(errorMessage);
    } finally {
        setIsLoading(false);
    }
  };

  return (
    <div className="container">
      <header>
        <h1>AI Oracle of Oddities</h1>
        <p>Ask a question and receive a cryptic prophecy, seeded by the blockchain.</p>
      </header>

      <main>
        <div className="form-group">
          <label htmlFor="personality-select">Choose the Oracle's Persona:</label>
          <select 
            id="personality-select"
            value={personality} 
            onChange={(e) => setPersonality(e.target.value)}
            disabled={isLoading}
          >
            <option value="a cryptic soothsayer">Cryptic Soothsayer</option>
            <option value="a cynical noir detective">Noir Detective</option>
            <option value="an overly enthusiastic space explorer">Space Explorer</option>
            <option value="a sarcastic cat">Sarcastic Cat</option>
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="question-input">Your Question:</label>
          <textarea
            id="question-input"
            rows="3"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="What does the future hold for decentralized systems?"
            disabled={isLoading}
          />
        </div>

        <button onClick={handleGetProphecy} disabled={isLoading}>
          {isLoading ? 'Consulting the Ether...' : 'Receive Prophecy'}
        </button>

        {error && <div className="error-message">{error}</div>}

        {prophecyData && (
          <div className="result-card">
            <h2>The Oracle Has Spoken:</h2>
            <p className="prophecy-text">"{prophecyData.prophecy}"</p>
            {!cid && (
              <button onClick={handleImmortalize} disabled={isLoading}>
                {isLoading ? 'Saving to the Ages...' : 'Immortalize on Filecoin'}
              </button>
            )}
          </div>
        )}

        {cid && (
          <div className="result-card cid-card">
            <h2>Immortalized!</h2>
            <p>Your prophecy is permanently stored on the decentralized web.</p>
            <p>
              <strong>CID:</strong> <span>{cid}</span>
            </p>
            <a 
              href={`https://gateway.lighthouse.storage/ipfs/${cid}`} 
              target="_blank" 
              rel="noopener noreferrer"
            >
              View on IPFS Gateway
            </a>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;