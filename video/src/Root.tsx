import React from 'react'
import { Composition } from 'remotion'
import storyboard from '../storyboard.json'
import { StrgzLaunchFilm, TOTAL_SEC } from './StrgzLaunchFilm'

export const RemotionRoot: React.FC = () => (
  <Composition
    id="StrgzLaunchFilm"
    component={StrgzLaunchFilm}
    durationInFrames={Math.round(TOTAL_SEC * storyboard.fps)}
    fps={storyboard.fps}
    width={storyboard.width}
    height={storyboard.height}
  />
)
