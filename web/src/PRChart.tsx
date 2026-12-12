import {useEffect, useRef} from 'react';
import {modelNames, type Benchmark, type Model} from './api';

export const colors: Record<Model,string> = {
  'Isolation Forest':'#8c565e', 'One-Class SVM':'#245e9e', 'Random Forest':'#ac1535', Autoencoder:'#5d4277',
};

export function PRChart({benchmark, model}: {benchmark: Benchmark; model: Model}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const element = canvas.current;
    if (!element) return;
    function draw() {
      if (!element) return;
      const context = element.getContext('2d');
      if (!context) return;
      const scale = Math.min(window.devicePixelRatio, 2);
      const width = element.clientWidth;
      const height = element.clientHeight;
      element.width = width * scale;
      element.height = height * scale;
      context.scale(scale, scale);
      const left = 42, right = width - 18, top = 14, bottom = height - 35;
      const x = (recall: number) => left + (right-left)*recall;
      const y = (precision: number) => bottom - (bottom-top)*precision;
      context.font = '11px monospace';
      context.strokeStyle = '#e9e0e0';
      context.fillStyle = '#654e51';
      for (let i = 0; i <= 5; i++) {
        const v = i/5;
        context.beginPath(); context.moveTo(left,y(v)); context.lineTo(right,y(v)); context.stroke();
        context.beginPath(); context.moveTo(x(v),top); context.lineTo(x(v),bottom); context.stroke();
        context.fillText(`${Math.round(v*100)}%`, 4, y(v)+4);
        context.fillText(`${Math.round(v*100)}%`, x(v)-10, bottom+20);
      }
      for (const name of [...modelNames.filter(name => name !== model), model]) {
        context.lineWidth = name === model ? 3 : 1.5;
        context.globalAlpha = name === model ? 1 : 0.72;
        context.strokeStyle = colors[name];
        context.beginPath();
        benchmark[name].curve.forEach((point, index) => {
          if (index === 0) context.moveTo(x(point.recall),y(point.precision));
          else context.lineTo(x(point.recall),y(point.precision));
        });
        context.stroke();
      }
    }
    const resized = new ResizeObserver(draw);
    resized.observe(element);
    draw();
    return () => resized.disconnect();
  }, [benchmark, model]);
  return <div><div className="axis-top">Precision</div>
    <canvas ref={canvas} aria-label="Test precision versus recall across model thresholds. Average precision and selected-threshold metrics are in the adjacent tables." role="img"/>
    <div className="axis-bottom">Recall</div>
    <div className="chart-key">{modelNames.map(name => <span key={name}><i style={{background:colors[name]}}/>{name}</span>)}</div>
  </div>;
}
