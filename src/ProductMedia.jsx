import { useEffect, useRef, useState } from 'react'

const PRODUCT_MODELS = {
  1: { file: 'turbo-racing-car.glb', alt: 'Red toy racing car with racing stripes, black wheels and a rear spoiler', orbit: '45deg 68deg 105%' },
  2: { file: 'dinosaur-explorer.glb', alt: 'Friendly green dinosaur toy with large amber eyes, a long tail and little claws', orbit: '45deg 72deg 112%' },
  3: { file: 'build-your-robot.glb', alt: 'Purple and orange toy robot with a bright blue face display, antenna and mechanical arms', orbit: '30deg 72deg 103%' },
  4: { file: 'world-explorer-puzzle.glb', alt: 'Illustrative wooden jigsaw puzzle with a colorful world map and one loose puzzle piece', orbit: '15deg 36deg 112%' },
}

export default function ProductMedia({ product }) {
  const model = PRODUCT_MODELS[product.id]
  const [active, setActive] = useState(false)
  const [ready, setReady] = useState(false)
  const [loaded, setLoaded] = useState(false)
  const [failed, setFailed] = useState(false)
  const viewer = useRef(null)

  useEffect(() => {
    if (!active || !model) return
    let cancelled = false
    import('@google/model-viewer')
      .then(() => { if (!cancelled) setReady(true) })
      .catch(() => { if (!cancelled) { setFailed(true); setActive(false) } })
    return () => { cancelled = true }
  }, [active, model])

  useEffect(() => {
    const el = viewer.current
    if (!active || !ready || !el) return
    const onLoad = () => setLoaded(true)
    const onError = () => { setFailed(true); setActive(false) }
    el.addEventListener('load', onLoad)
    el.addEventListener('error', onError)
    if (el.loaded) onLoad()
    return () => {
      el.removeEventListener('load', onLoad)
      el.removeEventListener('error', onError)
    }
  }, [active, ready])

  function toggleViewer() {
    setLoaded(false)
    setFailed(false)
    setActive((value) => !value)
  }

  const showing = Boolean(model && active && !failed)
  return (
    <div className="pd-media">
      <div className={`product-image large ${product.color}${showing ? ' product-viewer-stage' : ''}`}>
        <div className="discount-badge">-{product.discount}%</div>
        {showing ? (
          <>
            {ready && (
              <model-viewer
                ref={viewer}
                src={import.meta.env.BASE_URL + 'models/' + model.file}
                alt={model.alt}
                camera-controls
                disable-pan
                touch-action="pan-y"
                camera-orbit={model.orbit}
                min-camera-orbit="auto 18deg auto"
                max-camera-orbit="auto 90deg auto"
                environment-image="neutral"
                exposure="1.1"
                shadow-intensity="0.9"
                shadow-softness="0.85"
                interaction-prompt="none"
              />
            )}
            {!loaded && <p className="product-viewer-loading" role="status">Loading 3D preview...</p>}
            {loaded && <span className="product-viewer-label">INTERACTIVE 3D</span>}
          </>
        ) : (
          <div className="toy-emoji">{product.emoji}</div>
        )}
      </div>
      {model && <button className="view-3d-btn" type="button" onClick={toggleViewer} aria-pressed={showing}>
        {showing ? 'Back to image' : failed ? 'Retry 3D view' : 'View in 3D'}
      </button>}
      {showing && <p className="view-3d-hint">Drag to rotate · Pinch or scroll to zoom</p>}
      {failed && <p className="view-3d-hint" role="status">3D is unavailable. You can still shop normally.</p>}
    </div>
  )
}
