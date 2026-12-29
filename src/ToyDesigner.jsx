import { useEffect, useRef, useState } from 'react'
import './ToyDesigner.css'

const examples = [
  'A friendly green dragon with bright red wings',
  'A friendly purple robot with glow-in-the-dark stars',
  'A turquoise dinosaur with orange spots and a tiny backpack',
]
const api = import.meta.env.DEV ? 'http://localhost:5081/api/toy-design' : '/api/toy-design'

export default function ToyDesigner() {
  const [open, setOpen] = useState(false)
  const [prompt, setPrompt] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const [image, setImage] = useState('')
  const [design, setDesign] = useState('')
  const [remaining, setRemaining] = useState(null)
  const panel = useRef(null)
  const input = useRef(null)

  useEffect(() => {
    if (open) {
      panel.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
      input.current?.focus({ preventScroll: true })
    }
  }, [open])

  useEffect(() => {
    if (!open) return
    let active = true
    fetch(api + '/status', { cache: 'no-store' })
      .then(response => response.json())
      .then(status => { if (active && typeof status.remaining === 'number') setRemaining(status.remaining) })
      .catch(() => {})
    return () => { active = false }
  }, [open])

  async function generate(event) {
    event.preventDefault()
    const idea = prompt.trim()
    if (!idea || pending) return
    setPending(true)
    setError('')
    setImage('')
    try {
      const response = await fetch(api, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: idea }),
      })
      const quota = response.headers.get('X-ToyBox-Remaining')
      if (quota !== null) setRemaining(Number(quota))
      const body = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(body.message || 'Image generation is not available right now.')
      if (!body.imageBase64) throw new Error('No image was returned. Try again later.')
      setImage('data:image/png;base64,' + body.imageBase64)
      setDesign(idea)
    } catch (failure) {
      setError(failure.message === 'Failed to fetch' ? 'The design API is not connected yet.' : failure.message)
    } finally {
      setPending(false)
    }
  }

  return (
    <>
      <section className="ai-section">
        <div>
          <p className="eyebrow">TOYBOX AI · CREATIVE LAB</p>
          <h2>Meet ToyBox AI</h2>
          <p>What if your favorite toy looked exactly the way you imagined? Dream it up and create your own toy concept.</p>
        </div>
        <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? 'Close studio' : 'Design your own toy →'}
        </button>
      </section>
      {open && (
        <section ref={panel} className="toy-studio" aria-label="Design your own toy">
          <div className="studio-header">
            <div className="studio-kicker">IMAGINE · CREATE · PLAY</div>
            <h2>Design your own toy.</h2>
            <p>Choose anything from a superhero to a cuddly creature. Make it your own.</p>
          </div>
          <div className="studio-grid">
            <form className="studio-form" onSubmit={generate}>
              <label htmlFor="toy-description">Describe your dream toy</label>
              <textarea id="toy-description" ref={input} value={prompt} maxLength={400}
                onChange={event => setPrompt(event.target.value)} required
                placeholder="A superhero in emerald green and sunshine yellow..."
                disabled={pending} />
              <small>{prompt.length}/400 · No names, photos or personal information, please.</small>
              <p className="studio-label">Try an idea</p>
              <div className="studio-examples">
                {examples.map(example => <button type="button" key={example} disabled={pending} aria-pressed={prompt === example}
                  onClick={() => setPrompt(example)}>{example}</button>)}
              </div>
              <button className="studio-generate" disabled={pending || !prompt.trim() || remaining === 0}>
                {pending ? 'Designing your toy…' : '✦ Generate my toy'}
              </button>
              {remaining !== null && <p className="studio-note" aria-live="polite">
                {remaining === 0 ? 'All 10 shared demo attempts have been used.' : remaining + ' of 10 shared demo attempts remaining.'}
              </p>}
              <p className="studio-note">Concept artwork only; not a purchasable product. Created with a parent or guardian.</p>
              {error && <p role="alert" className="studio-error">{error}</p>}
            </form>
            <div className="studio-result" aria-live="polite" aria-busy={pending}>
              {image ? <>
                <img src={image} alt={'Generated toy concept: ' + design} />
                <div className="studio-result-caption"><strong>Your custom toy concept</strong><a href={image} download="toybox-concept.png">Download image ↓</a></div>
              </> : <div className="studio-placeholder">
                <span className={pending ? 'studio-spark studio-animate' : 'studio-spark'} aria-hidden="true">✦</span>
                <strong>{pending ? 'Creating your concept…' : 'Your imagination goes here'}</strong>
                <p>{pending ? 'A brand-new toy is taking shape.' : 'Your generated image will appear here.'}</p>
              </div>}
            </div>
          </div>
        </section>
      )}
    </>
  )
}
