export function BackgroundVideo() {
  return (
    <div className="fixed inset-0 z-0 h-dvh w-screen overflow-hidden bg-black">
      <video
        className="h-full w-full object-cover object-center"
        src="/videos/atlas-bg-pingpong.mp4"
        poster="/videos/atlas-bg-poster.jpg"
        autoPlay
        loop
        muted
        playsInline
        preload="auto"
        aria-hidden="true"
      />
      {/* Subtle cinematic vignette and contrast scrim for text legibility */}
      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            'radial-gradient(circle at 50% 50%, rgba(0, 0, 0, 0.28) 0%, rgba(0, 0, 0, 0.58) 70%, rgba(0, 0, 0, 0.78) 100%)',
        }}
      />
      <div
        className="pointer-events-none absolute inset-x-0 top-0 h-32"
        style={{
          background: 'linear-gradient(to bottom, rgba(0, 0, 0, 0.65) 0%, rgba(0, 0, 0, 0) 100%)',
        }}
      />
    </div>
  );
}
