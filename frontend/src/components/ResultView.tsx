interface Props {
  result: any;
}

export function ResultView({ result }: Props) {
  if (!result) return null;

  const isSuccess = result.status === 'success';

  return (
    <div style={{ marginTop: 16, padding: 12, border: `1px solid ${isSuccess ? '#66bb6a' : '#ef5350'}`, borderRadius: 4 }}>
      <h4 style={{ color: isSuccess ? '#66bb6a' : '#ef5350', marginBottom: 8 }}>
        {isSuccess ? '✓ Success' : '✗ Failed'} — {result.workflow || ''}
      </h4>

      {result.steps?.map((step: any, i: number) => (
        <div key={i} style={{ marginBottom: 8, padding: 8, background: '#0d1b2a', borderRadius: 4 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
            <span style={{ color: '#4fc3f7', fontSize: 12, fontWeight: 600 }}>{step.step}</span>
            <span style={{ color: step.status === 'success' ? '#66bb6a' : step.status === 'skipped' ? '#ff9800' : '#ef5350', fontSize: 11 }}>
              {step.status?.toUpperCase()}
            </span>
          </div>
          {step.stdout && <pre style={{ color: '#e0e0e0', fontSize: 11, margin: 0, whiteSpace: 'pre-wrap', maxHeight: 150, overflow: 'auto' }}>{step.stdout}</pre>}
          {step.stderr && <pre style={{ color: '#ef5350', fontSize: 11, margin: 0, whiteSpace: 'pre-wrap' }}>{step.stderr}</pre>}
          {step.error && <p style={{ color: '#ef5350', fontSize: 11, margin: 0 }}>{step.error}</p>}
          {step.errors && <ul style={{ color: '#ef5350', fontSize: 11, margin: 0, paddingLeft: 16 }}>{step.errors.map((e: string, j: number) => <li key={j}>{e}</li>)}</ul>}
        </div>
      ))}
    </div>
  );
}
