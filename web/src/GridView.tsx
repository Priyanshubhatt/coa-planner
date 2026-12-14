import type { Cell, PlanResult, Scenario } from "./api";

// Okabe-Ito colours: distinguishable with the common forms of colour blindness.
export const PLAN_COLOURS = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9"];

const MAX_SIZE = 480;

interface Props {
  scenario: Scenario;
  plans: PlanResult[];
  highlighted: number | null;
}

// Draws the grid with north (+y) at the top, so y is flipped when converting to SVG.
export function GridView({ scenario, plans, highlighted }: Props) {
  const { width, height } = scenario.grid;
  const size = Math.floor(MAX_SIZE / Math.max(width, height));
  const px = (x: number) => x * size;
  const py = (y: number) => (height - 1 - y) * size;
  const centre = ([x, y]: Cell): [number, number] => [px(x) + size / 2, py(y) + size / 2];

  const roughRows = new Set(scenario.terrain.rough.map((b) => b.row).filter((r) => r !== null));
  const roughCols = new Set(scenario.terrain.rough.map((b) => b.col).filter((c) => c !== null));

  const cells = [];
  for (let x = 0; x < width; x++) {
    for (let y = 0; y < height; y++) {
      const rough = roughRows.has(y) || roughCols.has(x);
      cells.push(
        <rect
          key={`${x},${y}`}
          x={px(x)}
          y={py(y)}
          width={size}
          height={size}
          fill={rough ? "url(#rough)" : "#fafafa"}
          stroke="#ddd"
        />,
      );
    }
  }

  return (
    <svg
      width={width * size}
      height={height * size}
      role="img"
      aria-label={`Map of ${scenario.name}`}
    >
      <defs>
        <pattern id="rough" width="6" height="6" patternUnits="userSpaceOnUse">
          <rect width="6" height="6" fill="#efe6d8" />
          <path d="M0,6 L6,0" stroke="#b9a684" strokeWidth="1" />
        </pattern>
      </defs>
      {cells}
      {scenario.hazards.map((h) => (
        <g key={h.name}>
          <rect
            x={px(h.x[0])}
            y={py(h.y[1])}
            width={(h.x[1] - h.x[0] + 1) * size}
            height={(h.y[1] - h.y[0] + 1) * size}
            fill="#d62728"
            fillOpacity={0.1 + h.loss_chance * 2}
            stroke="#d62728"
          />
          <title>{`${h.name}: ${Math.round(h.loss_chance * 100)}% loss chance per unit per cell`}</title>
        </g>
      ))}
      {plans.map((plan, i) => {
        // Nudge each route a little so routes that share cells stay visible.
        const offset = (i - (plans.length - 1) / 2) * Math.max(2, size / 10);
        const points = plan.path
          .map(centre)
          .map(([cx, cy]) => `${cx + offset},${cy + offset}`)
          .join(" ");
        const faded = highlighted !== null && highlighted !== i;
        return (
          <polyline
            key={plan.name}
            points={points}
            fill="none"
            stroke={PLAN_COLOURS[i % PLAN_COLOURS.length]}
            strokeWidth={highlighted === i ? 5 : 3}
            strokeOpacity={faded ? 0.15 : 0.9}
            strokeLinejoin="round"
          >
            <title>{plan.name}</title>
          </polyline>
        );
      })}
      <Marker cell={scenario.start} label="S" centre={centre} size={size} />
      <Marker cell={scenario.objective} label="O" centre={centre} size={size} />
    </svg>
  );
}

function Marker(props: {
  cell: Cell;
  label: string;
  size: number;
  centre: (c: Cell) => [number, number];
}) {
  const [cx, cy] = props.centre(props.cell);
  const r = props.size * 0.35;
  return (
    <g>
      <circle cx={cx} cy={cy} r={r} fill="#222" />
      <text
        x={cx}
        y={cy}
        fill="#fff"
        fontSize={r}
        fontWeight="bold"
        textAnchor="middle"
        dominantBaseline="central"
      >
        {props.label}
      </text>
    </g>
  );
}
