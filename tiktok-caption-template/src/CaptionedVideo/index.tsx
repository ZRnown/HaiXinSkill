import { Caption } from "@remotion/captions";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  AbsoluteFill,
  OffscreenCanvas2D,
  OffthreadVideo,
  Sequence,
  staticFile,
  useVideoConfig,
} from "remotion";
import { loadFont } from "../load-font";
import { IntroSubtitlePage } from "./IntroPage";
import { BilingualSubtitlePage } from "./BilingualPage";

// Intro ends at 11.58s = frame 694.8 at 60fps
const INTRO_END_FRAME = 695;

// Phrase data: each entry has {startFrame, durationFrames, spanish, english}
const PHRASE_DATA: Array<{
  startFrame: number;
  durationFrames: number;
  spanish: string;
  english: string;
}> = [
  { startFrame: 695, durationFrames: 120, spanish: "No sé. No sé.", english: "I don't know. I don't know." },
  { startFrame: 846, durationFrames: 166, spanish: "Vamos a comer. Vamos a comer.", english: "Let's go eat. Let's go eat." },
  { startFrame: 1136, durationFrames: 101, spanish: "Cállate. Cállate.", english: "Shut up. Shut up." },
  { startFrame: 1273, durationFrames: 170, spanish: "Ni idea. Ni idea.", english: "No idea. No idea." },
  { startFrame: 1484, durationFrames: 138, spanish: "En serio. En serio.", english: "Seriously. Seriously." },
  { startFrame: 1716, durationFrames: 101, spanish: "Tranquilo. Tranquilo.", english: "Calm down. Calm down." },
  { startFrame: 1838, durationFrames: 92, spanish: "Dame eso. Dame eso.", english: "Give me that. Give me that." },
  { startFrame: 1944, durationFrames: 137, spanish: "Vamos. Ven aquí. Ven aquí.", english: "Let's go. Come here. Come here." },
  { startFrame: 2137, durationFrames: 138, spanish: "Lo siento. Lo siento.", english: "I'm sorry. I'm sorry." },
  { startFrame: 2309, durationFrames: 191, spanish: "Me da igual. Me da igual.", english: "I don't care. I don't care." },
  { startFrame: 2555, durationFrames: 145, spanish: "No me importa. No me importa.", english: "I don't care. I don't care." },
  { startFrame: 2744, durationFrames: 106, spanish: "Por favor. Por favor.", english: "Please. Please." },
];

const WORDS_PER_PAGE = 3;

interface IntroPage {
  tokens: Array<{ text: string; fromMs: number; toMs: number }>;
  startMs: number;
  endMs: number;
}

function buildIntroPages(captions: Caption[]): IntroPage[] {
  const pages: IntroPage[] = [];
  let currentTokens: Array<{ text: string; fromMs: number; toMs: number }> = [];
  for (const cap of captions) {
    // Each caption is a single word with its own tokens
    const wordTokens = cap.tokens.map((t) => ({
      text: t.text,
      fromMs: t.fromMs,
      toMs: t.toMs,
    }));
    currentTokens.push(...wordTokens);
    if (currentTokens.length >= WORDS_PER_PAGE) {
      pages.push({
        tokens: currentTokens,
        startMs: currentTokens[0].fromMs,
        endMs: currentTokens[currentTokens.length - 1].toMs,
      });
      currentTokens = [];
    }
  }
  // Push remaining tokens
  if (currentTokens.length > 0) {
    pages.push({
      tokens: currentTokens,
      startMs: currentTokens[0].fromMs,
      endMs: currentTokens[currentTokens.length - 1].toMs,
    });
  }
  return pages;
}

export const CaptionedVideo: React.FC<{
  src: string;
}> = ({ src }) => {
  const [introSubtitles, setIntroSubtitles] = useState<Caption[]>([]);
  const { fps } = useVideoConfig();

  const subtitlesFile = staticFile("spanish_combined_lipsync_fixed.json");

  const fetchSubtitles = useCallback(async () => {
    try {
      await loadFont();
      const res = await fetch(subtitlesFile);
      const data = (await res.json()) as Caption[];
      setIntroSubtitles(data);
    } catch (e) {
      console.error("Failed to fetch subtitles", e);
    }
  }, []);

  useEffect(() => {
    fetchSubtitles();
  }, [fetchSubtitles]);

  // Only use intro captions (first 11580ms)
  const introOnly = useMemo(() => {
    return introSubtitles.filter((c) => c.endMs <= 11600);
  }, [introSubtitles]);

  // Build custom pages: 3 words per page
  const pages = useMemo(() => {
    return buildIntroPages(introOnly);
  }, [introOnly]);

  return (
    <AbsoluteFill style={{ backgroundColor: "black" }}>
      <AbsoluteFill>
        <OffthreadVideo
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
          }}
          src={src}
        />
      </AbsoluteFill>
      {/* Intro: Word-by-word highlighted English captions */}
      {pages.map((page, index) => {
        const nextPage = pages[index + 1] ?? null;
        const subtitleStartFrame = Math.round((page.startMs / 1000) * fps);
        const subtitleEndFrame = nextPage
          ? Math.round((nextPage.startMs / 1000) * fps)
          : INTRO_END_FRAME;
        const durationInFrames = subtitleEndFrame - subtitleStartFrame;
        if (durationInFrames <= 0) return null;

        return (
          <Sequence
            key={`intro-${index}`}
            from={subtitleStartFrame}
            durationInFrames={durationInFrames}
          >
            <IntroSubtitlePage tokens={page.tokens} pageStartMs={page.startMs} />
          </Sequence>
        );
      })}
      {/* Phrase: Bilingual capsule subtitles */}
      {PHRASE_DATA.map((phrase, index) => (
        <Sequence
          key={`phrase-${index}`}
          from={phrase.startFrame}
          durationInFrames={phrase.durationFrames}
          >
          <BilingualSubtitlePage
            spanish={phrase.spanish}
            english={phrase.english}
          />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
