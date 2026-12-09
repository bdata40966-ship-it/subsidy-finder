import {Composition} from 'remotion';
import {Unemployment} from './Unemployment';

export const RemotionRoot = () => {
  return (
    <Composition
      id="Unemployment"
      component={Unemployment}
      durationInFrames={840}
      fps={30}
      width={1080}
      height={1920}
    />
  );
};
