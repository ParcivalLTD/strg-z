import React from 'react'
import { Composition } from 'remotion'
import storyboard from '../storyboard.json'
import { StrgzLaunchFilm, TOTAL_SEC } from './StrgzLaunchFilm'
import { StrgzFilmV2, V2_TOTAL_SEC } from './v2/FilmV2'

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="StrgzLaunchFilm"
      component={StrgzLaunchFilm}
      durationInFrames={Math.round(TOTAL_SEC * storyboard.fps)}
      fps={storyboard.fps}
      width={storyboard.width}
      height={storyboard.height}
    />
    <Composition id="StrgzFilmV2" component={StrgzFilmV2} durationInFrames={Math.round(V2_TOTAL_SEC * 30)} fps={30} width={1920} height={1080} />
  </>
)
