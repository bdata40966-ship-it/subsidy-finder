import {AbsoluteFill, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

// 사실은 모두 unemployment.html(고용노동부 2026 기준)에 이미 실린 내용만 쓴다.
const BLUE = '#1B64DA';
const FONT = "'Malgun Gothic','Apple SD Gothic Neo','Noto Sans KR',sans-serif";

const Pop: React.FC<{delay?: number; children: React.ReactNode}> = ({delay = 0, children}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame: frame - delay, fps, config: {damping: 14, stiffness: 120}});
  return (
    <div style={{opacity: s, transform: `translateY(${(1 - s) * 40}px)`}}>{children}</div>
  );
};

const Chip: React.FC<{text: string}> = ({text}) => (
  <div
    style={{
      display: 'inline-block',
      background: '#fff',
      color: BLUE,
      fontSize: 48,
      fontWeight: 800,
      padding: '14px 36px',
      borderRadius: 999,
    }}
  >
    {text}
  </div>
);

const Frame: React.FC<{children: React.ReactNode}> = ({children}) => (
  <AbsoluteFill style={{background: BLUE, fontFamily: FONT, color: '#fff'}}>
    <div
      style={{
        position: 'absolute',
        top: 300,
        left: 100,
        right: 100,
        height: 950,
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        gap: 44,
        textAlign: 'center',
      }}
    >
      {children}
    </div>
  </AbsoluteFill>
);

const Big: React.FC<{children: React.ReactNode; size?: number}> = ({children, size = 112}) => (
  <div style={{fontSize: size, fontWeight: 900, lineHeight: 1.25, wordBreak: 'keep-all'}}>{children}</div>
);

const Sub: React.FC<{children: React.ReactNode}> = ({children}) => (
  <div style={{fontSize: 52, fontWeight: 700, lineHeight: 1.4, opacity: 0.92, wordBreak: 'keep-all'}}>{children}</div>
);

const Hook = () => (
  <Frame>
    <Pop><Chip text="2026년 기준" /></Pop>
    <Pop delay={4}><Big size={128}>퇴사하면<br />실업급여,<br />하루에 얼마?</Big></Pop>
  </Frame>
);

const Amount = () => {
  const frame = useCurrentFrame();
  const lo = Math.round(interpolate(frame, [0, 40], [60000, 66048], {extrapolateRight: 'clamp'}));
  const hi = Math.round(interpolate(frame, [0, 40], [60000, 68100], {extrapolateRight: 'clamp'}));
  return (
    <Frame>
      <Pop><Sub>1일 지급액</Sub></Pop>
      <Pop delay={4}>
        <Big size={118}>
          {lo.toLocaleString('ko-KR')}원
          <br />~ {hi.toLocaleString('ko-KR')}원
        </Big>
      </Pop>
      <Pop delay={12}><Sub>1일 8시간 근무 기준</Sub></Pop>
    </Frame>
  );
};

const Period = () => (
  <Frame>
    <Pop><Sub>받는 기간</Sub></Pop>
    <Pop delay={4}><Big size={140}>120~270일</Big></Pop>
    <Pop delay={12}><Sub>나이와 고용보험<br />가입 기간에 따라 달라요</Sub></Pop>
  </Frame>
);

const Condition: React.FC<{n: number; title: string; sub: string}> = ({n, title, sub}) => (
  <Frame>
    <Pop><Chip text={`조건 ${n}/3`} /></Pop>
    <Pop delay={4}><Big size={100}>{title}</Big></Pop>
    <Pop delay={10}><Sub>{sub}</Sub></Pop>
  </Frame>
);

const Cta = () => (
  <>
    <Frame>
      <Pop><Sub>내 금액은 얼마일까?</Sub></Pop>
      <Pop delay={4}><Big size={120}>10초면<br />계산돼요</Big></Pop>
      <Pop delay={12}>
        <div
          style={{
            display: 'inline-block',
            background: '#fff',
            color: BLUE,
            fontSize: 96,
            fontWeight: 900,
            padding: '20px 56px',
            borderRadius: 40,
          }}
        >
          check10.kr
        </div>
      </Pop>
    </Frame>
    <div
      style={{
        position: 'absolute',
        top: 1180,
        left: 100,
        right: 100,
        textAlign: 'center',
        fontFamily: FONT,
        fontSize: 36,
        color: '#fff',
        opacity: 0.85,
        lineHeight: 1.4,
      }}
    >
      출처: 고용노동부 · 고용보험법 (2026년 이직자 기준)
    </div>
  </>
);

export const Unemployment: React.FC = () => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [0, 840], [0, 100]);
  return (
    <AbsoluteFill style={{background: BLUE}}>
      <Sequence name="훅" from={0} durationInFrames={90}><Hook /></Sequence>
      <Sequence name="금액" from={90} durationInFrames={180}><Amount /></Sequence>
      <Sequence name="기간" from={270} durationInFrames={150}><Period /></Sequence>
      <Sequence name="조건1" from={420} durationInFrames={90}>
        <Condition n={1} title="고용보험 가입 180일 이상" sub="주 5일 근무면 약 7개월이 필요해요" />
      </Sequence>
      <Sequence name="조건2" from={510} durationInFrames={90}>
        <Condition n={2} title="내 뜻이 아닌 퇴사" sub="단순 자진퇴사는 대상이 아니에요 (정당한 사유는 예외)" />
      </Sequence>
      <Sequence name="조건3" from={600} durationInFrames={90}>
        <Condition n={3} title="적극적인 재취업 노력" sub="일할 의사와 능력이 있어야 해요" />
      </Sequence>
      <Sequence name="안내" from={690} durationInFrames={150}><Cta /></Sequence>
      <div style={{position: 'absolute', top: 120, left: 100, right: 100, height: 12, background: 'rgba(255,255,255,.3)', borderRadius: 6}}>
        <div style={{width: `${progress}%`, height: '100%', background: '#fff', borderRadius: 6}} />
      </div>
    </AbsoluteFill>
  );
};
