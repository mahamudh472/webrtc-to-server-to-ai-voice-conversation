import React, { useEffect, useState } from "react";

function App() {
  const [summaries, setSummaries] = useState([]);

  useEffect(() => {
    fetch("/api/summaries/")
      .then((r) => r.json())
      .then(setSummaries)
      .catch(console.error);
  }, []);

  return (
    <div style={{ padding: 20 }}>
      <h1>Call Summaries</h1>
      <pre style={{ whiteSpace: "pre-wrap" }}>{JSON.stringify(summaries, null, 2)}</pre>
    </div>
  );
}

export default App;
