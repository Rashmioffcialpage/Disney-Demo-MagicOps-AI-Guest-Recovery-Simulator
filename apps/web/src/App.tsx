import { useState } from 'react'
import DemoSelector from './DemoSelector'
import './App.css'
import InvestigationPanel from './InvestigationPanel'
import GuestCase from './GuestCase'

function ParkScene() {
  return (
    <img
      className="park-scene"
      src="/images/cinderella-castle.jpg"
      alt="Cinderella Castle at Walt Disney World photographed at night"
      fetchPriority="high"
    />
  )
}

function Lumi() {
  return (
    <div className="lumi" aria-hidden="true">
      <svg viewBox="0 0 160 180">
        <ellipse cx="80" cy="166" rx="38" ry="7" fill="#100e26" opacity=".4" />
        <path d="M45 100Q22 60 50 33Q80 6 110 33Q138 60 115 105Z" fill="#ddd2ff" />
        <path d="M48 95Q80 73 112 95L126 150Q80 177 34 150Z" fill="#8672cf" />
        <path d="M68 106L80 142L92 106" fill="#fff0dc" />
        <ellipse cx="80" cy="65" rx="32" ry="37" fill="#ffe5d7" />
        <path d="M46 65Q40 18 82 22Q122 22 115 65L99 44L88 59L69 42L48 69Z" fill="#ddd2ff" />
        <ellipse cx="66" cy="69" rx="5" ry="8" fill="#50406f" />
        <ellipse cx="94" cy="69" rx="5" ry="8" fill="#50406f" />
        <circle cx="67" cy="66" r="2" fill="white" />
        <circle cx="95" cy="66" r="2" fill="white" />
        <path d="M75 85Q80 89 85 85" fill="none" stroke="#af6579" strokeWidth="2" />
        <ellipse cx="55" cy="80" rx="6" ry="3" fill="#edb1b5" opacity=".6" />
        <ellipse cx="105" cy="80" rx="6" ry="3" fill="#edb1b5" opacity=".6" />
        <path d="M110 38L119 19L127 38L119 46Z" fill="#f9d89c" />
        <path d="M38 124L21 111M122 124L139 104" stroke="#ffe5d7" strokeWidth="10" strokeLinecap="round" />
        <path d="M139 104L147 78" stroke="#edce90" strokeWidth="3" />
        <path d="M147 68L151 76L160 79L151 82L147 91L144 82L135 79L144 76Z" fill="#ffe3a2" />
      </svg>
    </div>
  )
}

export default function App() {
  const [caseId, setCaseId] = useState(() => sessionStorage.getItem("magicops-case") || "CASE-001")

  return (
    <main>
      <header className="topbar">
        <a className="brand" href="#" aria-label="MagicOps home">
          <span className="brand-mark">✧</span>
          <span>MagicOps <small>LANTERN VALE</small></span>
        </a>
        <span className="demo-badge"><i /> Independent simulator</span>
      </header>

      <section className="hero">
        <ParkScene />
        <div className="scene-shade" />
        <div className="lanterns" aria-hidden="true">
          {Array.from({ length: 9 }, (_, i) => (
            <span key={i} style={{
              left: `${8 + i * 11}%`,
              animationDelay: `${-i * 1.8}s`,
              animationDuration: `${14 + i % 4 * 3}s`,
            }} />
          ))}
        </div>
        <div className="hero-copy">
          <p className="eyebrow">BEHIND EVERY EXTRAORDINARY DAY</p>
          <h1>A little clarity.<br /><em>A little magic.</em></h1>
          <p className="hero-description">
            Help your team turn a disrupted visit into a thoughtful next step.
            Evidence first. People always.
          </p>
          <button className="gold-button" onClick={() => {
            document.getElementById('workspace')?.scrollIntoView({ behavior: 'smooth' })
          }}>
            Enter the workbench <span>↗</span>
          </button>
          <p className="hero-note">Fictional guests. Simulated systems. Real engineering.</p>
        </div>
        <div className="park-caption">
          <a
            href="https://commons.wikimedia.org/wiki/File:Cinderella%27s_Castle_at_Night.jpg"
            target="_blank"
            rel="noreferrer"
          >
            Cinderella Castle · Photo: Dancorona21
          </a>
          {' · '}
          <a
            href="https://creativecommons.org/licenses/by-sa/4.0/"
            target="_blank"
            rel="noreferrer"
          >
            CC BY-SA 4.0
          </a>
          <br />
          Display cropped with overlay · Fictional simulator, not a Disney product
        </div>
      </section>

      <section className="workspace" id="workspace">
        <div className="section-heading">
          <div>
            <p className="eyebrow">GUEST RECOVERY WORKBENCH</p>
            <h2>Make room for a better ending.</h2>
          </div>
          <span className="subtle-badge">Investigation workspace</span>
        </div>

        <DemoSelector onCase={setCaseId} />
        <div className="workspace-grid" key={caseId}>
          <GuestCase caseId={caseId} />

          <article className="card assistant-card">
            <div className="assistant-intro">
              <Lumi />
              <div>
                <p className="eyebrow">MEET YOUR OPERATIONS COMPANION</p>
                <h3>Hi, I’m Lumi.</h3>
                <p>I’ll help gather the evidence. Your team stays in charge of the decision.</p>
              </div>
            </div>
            <InvestigationPanel caseId={caseId} />

          </article>
        </div>
      </section>

      <footer>
        <span>✧ MagicOps AI · An independent portfolio prototype</span>
        <span>Original fictional park · Not affiliated with Disney</span>
      </footer>
    </main>
  )
}

