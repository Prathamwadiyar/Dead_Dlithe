import { useRef } from 'react';
import { Link } from 'react-router-dom';
import gsap from 'gsap';
import { useGSAP } from '@gsap/react';
import { ArrowRight } from 'lucide-react';
import { BackgroundVideo } from '../components/BackgroundVideo';
import { Navbar } from '../components/Navbar';

gsap.registerPlugin(useGSAP);

export function LandingPage() {
  const containerRef = useRef<HTMLDivElement>(null);

  useGSAP(
    () => {
      const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (prefersReducedMotion) return;

      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.from('.nav-reveal', {
        y: -14,
        opacity: 0,
        duration: 0.7,
      })
        .from(
          '.hero-title',
          {
            y: 22,
            opacity: 0,
            duration: 0.9,
          },
          '-=0.35'
        )
        .from(
          '.hero-cta',
          {
            y: 16,
            opacity: 0,
            duration: 0.75,
          },
          '-=0.55'
        );
    },
    { scope: containerRef }
  );

  return (
    <div
      ref={containerRef}
      className="relative h-dvh w-screen overflow-hidden bg-black text-white select-none"
    >
      <BackgroundVideo />
      <Navbar />

      <main className="relative z-10 flex h-full w-full flex-col items-center justify-center px-6 text-center">
        <h1
          className="hero-title max-w-4xl font-bold tracking-[-0.035em] text-white leading-[1.04]"
          style={{
            fontSize: 'clamp(2.5rem, 6.2vw, 5.25rem)',
            textShadow: '0 4px 32px rgba(0, 0, 0, 0.65)',
          }}
        >
          See Beyond the Code.
        </h1>

        <div className="hero-cta mt-8 sm:mt-10">
          <Link
            to="/app"
            className="group inline-flex items-center gap-3 rounded-full border border-white/25 bg-white/10 px-7 py-3.5 text-sm sm:text-base font-semibold tracking-wide text-white backdrop-blur-md transition-all duration-300 hover:border-white/50 hover:bg-white hover:text-black focus:outline-none focus-visible:ring-2 focus-visible:ring-white/70"
          >
            <span>Explore ATLAS</span>
            <ArrowRight
              className="h-4 w-4 transition-transform duration-300 group-hover:translate-x-1"
              aria-hidden="true"
            />
          </Link>
        </div>
      </main>
    </div>
  );
}
