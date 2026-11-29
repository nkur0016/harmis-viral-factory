import React from "react";
import { Composition } from "remotion";
import { Reel, ReelProps, defaultProps } from "./Reel";
import { Story, StoryProps, storyDefaults } from "./Story";
import { Editorial, EditorialProps, editorialDefaults } from "./Editorial";
import { CinemaEngine, CinemaProps, cinemaDefaults } from "./CinemaEngine";
import { BlueprintReel, BlueprintProps, blueprintDefaults } from "./BlueprintReel";
import { PaintMotion, PaintMotionProps, paintMotionDefaults } from "./PaintMotion";
import { CinemaDoc, CinemaDocProps, cinemaDocDefaults } from "./CinemaDoc";
import { Rea2DSample, Rea2DSampleProps, rea2DSampleDefaults } from "./Rea2DSample";
import { DarkPsych2D, DarkPsych2DProps, darkPsych2DDefaults } from "./DarkPsych2D";
import { DarkPsych2DShort, darkPsych2DShortDefaults } from "./DarkPsych2DShort";
import { OpusDirector, OpusProps, opusDefaults } from "./OpusDirector";

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="DarkPsych2D"
      component={DarkPsych2D as unknown as React.FC<Record<string, unknown>>}
      width={1920} height={1080} fps={30} durationInFrames={900}
      defaultProps={darkPsych2DDefaults as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as DarkPsych2DProps).duration * 30)) })}
    />
    <Composition
      id="DarkPsych2DShort"
      component={DarkPsych2DShort as unknown as React.FC<Record<string, unknown>>}
      width={1080} height={1920} fps={30} durationInFrames={900}
      defaultProps={darkPsych2DShortDefaults as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as DarkPsych2DProps).duration * 30)) })}
    />
    <Composition
      id="Rea2DSample"
      component={Rea2DSample as unknown as React.FC<Record<string, unknown>>}
      width={1920} height={1080} fps={30} durationInFrames={900}
      defaultProps={rea2DSampleDefaults as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as Rea2DSampleProps).duration * 30)) })}
    />
    <Composition
      id="CinemaDoc"
      component={CinemaDoc as unknown as React.FC<Record<string, unknown>>}
      width={1920} height={1080} fps={30} durationInFrames={900}
      defaultProps={cinemaDocDefaults as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as CinemaDocProps).duration * 30)) })}
    />
    <Composition
      id="OpusDirector"
      component={OpusDirector as unknown as React.FC<Record<string, unknown>>}
      width={1080} height={1920} fps={30} durationInFrames={900}
      defaultProps={opusDefaults as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as OpusProps).duration * 30)) })}
    />
    <Composition
      id="PaintMotion"
      component={PaintMotion as unknown as React.FC<Record<string, unknown>>}
      width={1920} height={1080} fps={30} durationInFrames={900}
      defaultProps={paintMotionDefaults as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as PaintMotionProps).duration * 30)) })}
    />
    <Composition
      id="BlueprintReel"
      component={BlueprintReel as unknown as React.FC<Record<string, unknown>>}
      width={1080} height={1920} fps={30} durationInFrames={900}
      defaultProps={blueprintDefaults as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as BlueprintProps).duration * 30)) })}
    />
    <Composition
      id="BlueprintWide"
      component={BlueprintReel as unknown as React.FC<Record<string, unknown>>}
      width={1920} height={1080} fps={30} durationInFrames={900}
      defaultProps={blueprintDefaults as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as BlueprintProps).duration * 30)) })}
    />
    <Composition
      id="CinemaReel"
      component={CinemaEngine as unknown as React.FC<Record<string, unknown>>}
      width={1080} height={1920} fps={30} durationInFrames={900}
      defaultProps={cinemaDefaults as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as CinemaProps).duration * 30)) })}
    />
    <Composition
      id="CinemaLong"
      component={CinemaEngine as unknown as React.FC<Record<string, unknown>>}
      width={1920} height={1080} fps={30} durationInFrames={1800}
      defaultProps={cinemaDefaults as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as CinemaProps).duration * 30)) })}
    />
    <Composition
      id="Editorial"
      component={Editorial as unknown as React.FC<Record<string, unknown>>}
      width={1080} height={1920} fps={30} durationInFrames={900}
      defaultProps={editorialDefaults as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as EditorialProps).duration * 30)) })}
    />
    <Composition
      id="Reel"
      component={Reel as unknown as React.FC<Record<string, unknown>>}
      width={1080} height={1920} fps={30} durationInFrames={900}
      defaultProps={defaultProps as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as ReelProps).duration * 30)) })}
    />
    <Composition
      id="Story"
      component={Story as unknown as React.FC<Record<string, unknown>>}
      width={1080} height={1920} fps={30} durationInFrames={900}
      defaultProps={storyDefaults as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.max(60, Math.ceil((props as unknown as StoryProps).duration * 30)) })}
    />
  </>
);
