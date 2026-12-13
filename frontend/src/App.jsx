import { useEffect } from "react";
import "./App.css";
import Header from "./components/Header";
import Hero from "./components/Hero";
import Disclaimer from "./components/Disclaimer";
import Footer from "./components/Footer";
import ComparePlayers from "./pages/ComparePlayers";
import { trackVisit } from "./api/visit";

function App() {
  useEffect(() => {
    trackVisit();
  }, []);

  return (
    <div className="site-shell">
      <Header />
      <main>
        <Hero />
        <section id="compare" className="compare-section">
          <ComparePlayers />
        </section>
        <Disclaimer />
      </main>
      <Footer />
    </div>
  );
}

export default App;