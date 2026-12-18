import React from 'react'
import { Composition } from 'remotion'
import storyboard from '../storyboard.json'
import { StrgzLaunchFilm } from './StrgzLaunchFilm'

export const RemotionRoot: React.FC = () => {
  const durationInFrames = Math.round(storyboard.targetDurationSec * storyboard.fps)
  return (
    <Composition
      id="StrgzLaunchFilm"
      component={StrgzLaunchFilm}
      durationInFrames={durationInFrames}
      fps={storyboard.fps}
      width={storyboard.width}
      height={storyboard.height}
    />
  )
}
