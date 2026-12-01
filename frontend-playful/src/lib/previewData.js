/** Sample Northwind Analytics team, six weeks after the Spark course opened. */

const sparkConcepts = [
	{ id: 'spark_big_data_fundamentals', short: 'Big data', title: 'Big Data Fundamentals', blocks: 'Architecture and the concepts under it' },
	{ id: 'spark_distributed_storage', short: 'Storage', title: 'Distributed Storage Fundamentals', blocks: 'Partitioning, shuffles, and caching' },
	{ id: 'spark_architecture', short: 'Architecture', title: 'Spark Architecture', blocks: 'RDDs, transforms, and DataFrames' },
	{ id: 'spark_rdds', short: 'RDDs', title: 'RDDs and Lazy Evaluation', blocks: 'Transforms and DataFrames' },
	{ id: 'spark_transformations_actions', short: 'Transforms', title: 'Transformations vs Actions', blocks: 'Shuffles' },
	{ id: 'spark_dataframes', short: 'DataFrames', title: 'DataFrames and the SQL API', blocks: 'Partitioning and caching' },
	{ id: 'spark_partitioning', short: 'Partitioning', title: 'Spark Partitioning', blocks: 'Shuffles and joins' },
	{ id: 'spark_shuffles', short: 'Shuffles', title: 'Shuffles and Wide Dependencies', blocks: 'Joins and tuning' },
	{ id: 'spark_joins', short: 'Joins', title: 'Join Strategies', blocks: 'Tuning, when joins are the missing prerequisite' },
	{ id: 'spark_caching', short: 'Caching', title: 'Caching and Persistence', blocks: 'Memory choices later in the path' },
	{ id: 'spark_optimization', short: 'Tuning', title: 'Performance Tuning and Optimization', blocks: 'Nothing downstream. This is the end of the path' }
];

const sqlConcepts = [
	{ id: 'sql_relational_model', short: 'Relational', title: 'The Relational Model', blocks: 'SELECT and modeling' },
	{ id: 'sql_select_basics', short: 'SELECT', title: 'SELECT Fundamentals', blocks: 'Filtering' },
	{ id: 'sql_filtering', short: 'Filtering', title: 'Filtering and Predicates', blocks: 'Grouping and joins' },
	{ id: 'sql_aggregations', short: 'Grouping', title: 'Aggregations and GROUP BY', blocks: 'Subqueries and windows' },
	{ id: 'sql_joins', short: 'Joins', title: 'Joins', blocks: 'Subqueries, modeling, and indexes' },
	{ id: 'sql_subqueries', short: 'CTEs', title: 'Subqueries and CTEs', blocks: 'Windows and query plans' },
	{ id: 'sql_window_functions', short: 'Windows', title: 'Window Functions', blocks: 'Sessionization and other analytical patterns' },
	{ id: 'sql_indexes', short: 'Indexes', title: 'Indexes and Query Performance', blocks: 'Reading execution plans' },
	{ id: 'sql_query_optimization', short: 'Plans', title: 'Query Optimization and Execution Plans', blocks: 'Nothing downstream. This is the end of the path' }
];

function pack(concepts, values) {
	if (values.length !== concepts.length) {
		throw new Error(`Expected ${concepts.length} scores, got ${values.length}`);
	}
	return Object.fromEntries(concepts.map((c, i) => [c.id, values[i]]));
}

export const org = {
	name: 'Northwind Analytics',
	plan: 'Business',
	seatLimit: 25,
	opened: '19 Oct 2026',
	asOf: '30 Nov 2026'
};

export const trendLabels = ['19 Oct', '26 Oct', '2 Nov', '9 Nov', '16 Nov', '30 Nov'];
export const priorLevels = [31, 37, 43, 48, 54];

export const courses = {
	spark: {
		id: 'spark',
		name: 'Apache Spark',
		blurb: 'Eleven people have a diagnostic. Outlines mark the root gap. A red cell without an outline is usually downstream of one.',
		concepts: sparkConcepts
	},
	sql: {
		id: 'sql',
		name: 'SQL',
		blurb: 'Six of the Spark learners also started SQL. The early columns are solid. Window functions is where this group thins out.',
		concepts: sqlConcepts
	}
};

export const learners = [
	{
		id: 'priya',
		name: 'Priya Shah',
		email: 'priya@northwind.example',
		role: 'learner',
		team: 'Analytics',
		xp: 2140,
		streak: 14,
		lastActive: 'Today',
		lastActiveDays: 0,
		courses: {
			spark: {
				level: 78,
				lessons: 24,
				lessonsThisWeek: 4,
				rootGaps: ['spark_optimization'],
				focus: 'Tuning is the only Spark concept still under 60. She started an AQE lesson yesterday.',
				scores: pack(sparkConcepts, [94, 91, 88, 86, 84, 90, 82, 79, 74, 81, 57])
			},
			sql: {
				level: 80,
				lessons: 11,
				lessonsThisWeek: 2,
				rootGaps: ['sql_window_functions'],
				focus: 'Window functions at 54. The rest of the core SQL path is solid.',
				scores: pack(sqlConcepts, [92, 94, 90, 88, 85, 80, 54, 76, null])
			}
		}
	},
	{
		id: 'jonah',
		name: 'Jonah Blake',
		email: 'jonah@northwind.example',
		role: 'learner',
		team: 'Platform',
		xp: 1760,
		streak: 8,
		lastActive: 'Today',
		lastActiveDays: 0,
		courses: {
			spark: {
				level: 74,
				lessons: 19,
				lessonsThisWeek: 3,
				rootGaps: ['spark_joins'],
				focus: 'Join strategies at 58. The open question is broadcast versus sort-merge.',
				scores: pack(sparkConcepts, [90, 88, 85, 80, 78, 86, 76, 71, 58, 73, 49])
			},
			sql: {
				level: 70,
				lessons: 8,
				lessonsThisWeek: 1,
				rootGaps: ['sql_window_functions'],
				focus: 'Windows at 46. The last quiz broke on rank versus row number.',
				scores: pack(sqlConcepts, [88, 90, 86, 84, 82, 70, 46, 64, null])
			}
		}
	},
	{
		id: 'elena',
		name: 'Elena Voss',
		email: 'elena@northwind.example',
		role: 'learner',
		team: 'Analytics',
		xp: 1980,
		streak: 11,
		lastActive: 'Yesterday',
		lastActiveDays: 1,
		courses: {
			spark: {
				level: 84,
				lessons: 22,
				lessonsThisWeek: 3,
				rootGaps: [],
				focus: 'First person with no Spark root gap left. She opened the SQL course this week.',
				scores: pack(sparkConcepts, [95, 90, 91, 88, 86, 93, 84, 80, 76, 85, 72])
			},
			sql: {
				level: 88,
				lessons: 12,
				lessonsThisWeek: 3,
				rootGaps: [],
				focus: 'Ahead of the SQL group. Query plans is in progress and already above the weak line.',
				scores: pack(sqlConcepts, [95, 96, 94, 92, 90, 88, 86, 84, 71])
			}
		}
	},
	{
		id: 'chris',
		name: 'Chris Nguyen',
		email: 'chris@northwind.example',
		role: 'learner',
		team: 'Platform',
		xp: 1320,
		streak: 9,
		lastActive: 'Yesterday',
		lastActiveDays: 1,
		courses: {
			spark: {
				level: 64,
				lessons: 14,
				lessonsThisWeek: 4,
				rootGaps: ['spark_shuffles'],
				focus: 'Cleared storage this week, 42 to 79. Shuffles at 48 is now the root gap.',
				scores: pack(sparkConcepts, [86, 79, 83, 75, 71, 80, 64, 48, null, 70, null])
			}
		}
	},
	{
		id: 'hannah',
		name: 'Hannah Cole',
		email: 'hannah@northwind.example',
		role: 'learner',
		team: 'Analytics',
		xp: 1210,
		streak: 3,
		lastActive: '2 days ago',
		lastActiveDays: 2,
		courses: {
			spark: {
				level: 67,
				lessons: 13,
				lessonsThisWeek: 2,
				rootGaps: ['spark_joins'],
				focus: 'Joins at 41. Tuning is low because it depends on joins, not because memory is the gap.',
				scores: pack(sparkConcepts, [83, 80, 78, 74, 70, 76, 69, 62, 41, 73, 38])
			},
			sql: {
				level: 66,
				lessons: 7,
				lessonsThisWeek: 1,
				rootGaps: ['sql_window_functions'],
				focus: 'Windows at 41. Indexes are fine, so this is not an indexing problem.',
				scores: pack(sqlConcepts, [84, 86, 80, 78, 74, 69, 41, 68, null])
			}
		}
	},
	{
		id: 'mateo',
		name: 'Mateo Alvarez',
		email: 'mateo@northwind.example',
		role: 'learner',
		team: 'Platform',
		xp: 980,
		streak: 6,
		lastActive: 'Yesterday',
		lastActiveDays: 1,
		courses: {
			spark: {
				level: 47,
				lessons: 11,
				lessonsThisWeek: 3,
				rootGaps: ['spark_distributed_storage'],
				focus: 'Partitioning and shuffles look like the failure. Both trace back to storage at 42.',
				scores: pack(sparkConcepts, [74, 42, 68, 60, 62, 63, 36, 29, null, 48, null])
			},
			sql: {
				level: 45,
				lessons: 4,
				lessonsThisWeek: 1,
				rootGaps: ['sql_filtering'],
				focus: 'Filtering at 48, including NULL handling. The low join score is a symptom.',
				scores: pack(sqlConcepts, [70, 66, 48, 40, 33, null, null, null, null])
			}
		}
	},
	{
		id: 'samira',
		name: 'Samira Haddad',
		email: 'samira@northwind.example',
		role: 'learner',
		team: 'Platform',
		xp: 860,
		streak: 4,
		lastActive: '3 days ago',
		lastActiveDays: 3,
		courses: {
			spark: {
				level: 52,
				lessons: 9,
				lessonsThisWeek: 2,
				rootGaps: ['spark_distributed_storage'],
				focus: 'Storage at 48. She is still active, but downstream quizzes will not move until this does.',
				scores: pack(sparkConcepts, [81, 48, 77, 70, 66, 72, 41, 35, null, 52, null])
			},
			sql: {
				level: 64,
				lessons: 6,
				lessonsThisWeek: 1,
				rootGaps: ['sql_subqueries'],
				focus: 'CTEs at 58. The windows score is low because it sits downstream of that gap.',
				scores: pack(sqlConcepts, [78, 80, 74, 71, 62, 58, 36, 60, null])
			}
		}
	},
	{
		id: 'nina',
		name: 'Nina Kapoor',
		email: 'nina@northwind.example',
		role: 'learner',
		team: 'Analytics',
		xp: 740,
		streak: 2,
		lastActive: '2 days ago',
		lastActiveDays: 2,
		courses: {
			spark: {
				level: 51,
				lessons: 8,
				lessonsThisWeek: 2,
				rootGaps: ['spark_rdds', 'spark_partitioning'],
				focus: 'Two roots: RDDs at 58, one quiz from clearing, and partitioning at 44.',
				scores: pack(sparkConcepts, [80, 61, 72, 58, 52, 60, 44, 31, null, 50, null])
			}
		}
	},
	{
		id: 'omar',
		name: 'Omar Farouk',
		email: 'omar@northwind.example',
		role: 'learner',
		team: 'Platform',
		xp: 610,
		streak: 1,
		lastActive: '5 days ago',
		lastActiveDays: 5,
		courses: {
			spark: {
				level: 44,
				lessons: 7,
				lessonsThisWeek: 1,
				rootGaps: ['spark_architecture'],
				focus: 'Architecture at 40 is blocking RDDs, transforms, and DataFrames.',
				scores: pack(sparkConcepts, [76, 70, 40, 34, 30, 44, 50, null, null, null, null])
			}
		}
	},
	{
		id: 'luis',
		name: 'Luis Ortega',
		email: 'luis@northwind.example',
		role: 'learner',
		team: 'New hire',
		xp: 690,
		streak: 0,
		lastActive: '4 days ago',
		lastActiveDays: 4,
		courses: {
			spark: {
				level: 49,
				lessons: 8,
				lessonsThisWeek: 1,
				rootGaps: ['spark_distributed_storage', 'spark_rdds'],
				focus: 'Two roots, storage and RDDs, and no lesson in four days.',
				scores: pack(sparkConcepts, [66, 52, 63, 48, 44, 51, 33, null, null, 42, null])
			}
		}
	},
	{
		id: 'aisha',
		name: 'Aisha Rahman',
		email: 'aisha@northwind.example',
		role: 'learner',
		team: 'Platform',
		xp: 540,
		streak: 0,
		lastActive: '9 days ago',
		lastActiveDays: 9,
		courses: {
			spark: {
				level: 39,
				lessons: 6,
				lessonsThisWeek: 0,
				rootGaps: ['spark_big_data_fundamentals', 'spark_distributed_storage'],
				focus: 'No lesson in 9 days. Storage is at 33, and big data fundamentals is still weak.',
				scores: pack(sparkConcepts, [58, 33, 51, 40, 38, 44, 22, null, null, null, null])
			}
		}
	},
	{
		id: 'devon',
		name: 'Devon Park',
		email: 'devon@northwind.example',
		role: 'learner',
		team: 'New hire',
		xp: 0,
		streak: 0,
		lastActive: '12 days ago',
		lastActiveDays: 12,
		courses: {
			spark: {
				level: null,
				lessons: 0,
				lessonsThisWeek: 0,
				rootGaps: [],
				focus: 'Joined 12 days ago. The Spark diagnostic has not been opened.',
				scores: pack(sparkConcepts, [null, null, null, null, null, null, null, null, null, null, null])
			}
		}
	}
];

export const staff = [
	{
		id: 'jordan',
		name: 'Jordan Hale',
		email: 'jordan@northwind.example',
		role: 'owner',
		team: 'Leadership',
		xp: 460,
		streak: 2,
		lastActive: '6 days ago',
		lastActiveDays: 6,
		courses: {}
	},
	{
		id: 'riley',
		name: 'Riley Chen',
		email: 'riley@northwind.example',
		role: 'manager',
		team: 'L&D',
		xp: 210,
		streak: 1,
		lastActive: 'Yesterday',
		lastActiveDays: 1,
		courses: {}
	}
];

export const STATUS_LABEL = {
	clear: 'Clear',
	'on-track': 'On track',
	blocked: 'Blocked',
	stalled: 'Stalled',
	'not-started': 'Not started',
	'not-enrolled': 'Staff'
};

export const STATUS_TAG = {
	clear: 'tag-up',
	'on-track': 'tag-accent',
	blocked: 'tag-warn',
	stalled: 'tag-danger',
	'not-started': 'tag-dim',
	'not-enrolled': 'tag-dim'
};

const STATUS_RANK = {
	stalled: 0,
	'not-started': 1,
	blocked: 2,
	'on-track': 3,
	clear: 4,
	'not-enrolled': 5
};

export function conceptById(courseId, conceptId) {
	return courses[courseId].concepts.find((c) => c.id === conceptId) ?? null;
}

export function scoreBand(score) {
	if (score == null) return 'empty';
	if (score < 40) return 'low';
	if (score < 60) return 'mid';
	if (score < 80) return 'ok';
	return 'high';
}

export function learnerStatus(person, courseId) {
	const course = person.courses[courseId];
	if (!course) return 'not-enrolled';
	const scored = Object.values(course.scores).some((v) => v != null);
	if (!scored) return 'not-started';
	if (person.lastActiveDays >= 7) return 'stalled';
	if (!course.rootGaps.length) return 'clear';
	const worst = Math.min(...course.rootGaps.map((id) => course.scores[id] ?? 0));
	if (worst < 50) return 'blocked';
	return 'on-track';
}

export function enrolled(courseId) {
	return learners.filter((p) => p.courses[courseId]);
}

export function columnSummary(people, courseId, conceptId) {
	const scores = people
		.map((p) => p.courses[courseId]?.scores[conceptId])
		.filter((s) => s != null);
	if (!scores.length) return { avg: null, n: 0, weak: 0 };
	const avg = Math.round(scores.reduce((sum, n) => sum + n, 0) / scores.length);
	return { avg, n: scores.length, weak: scores.filter((s) => s < 60).length };
}

export function rootGapHeat(courseId) {
	const counts = new Map();
	for (const person of enrolled(courseId)) {
		for (const id of person.courses[courseId].rootGaps) {
			counts.set(id, (counts.get(id) ?? 0) + 1);
		}
	}
	return [...counts.entries()]
		.map(([id, count]) => ({ ...conceptById(courseId, id), count }))
		.sort((a, b) => b.count - a.count || a.title.localeCompare(b.title));
}

export function rosterRows() {
	return [...learners, ...staff].sort((a, b) => {
		const ra = STATUS_RANK[learnerStatus(a, 'spark')];
		const rb = STATUS_RANK[learnerStatus(b, 'spark')];
		if (ra !== rb) return ra - rb;
		const wa = worstRoot(a);
		const wb = worstRoot(b);
		if (wa !== wb) return wa - wb;
		return a.name.localeCompare(b.name);
	});
}

function worstRoot(person) {
	const course = person.courses.spark;
	if (!course?.rootGaps?.length) return 101;
	return Math.min(...course.rootGaps.map((id) => course.scores[id] ?? 0));
}

export function initials(name) {
	return name
		.split(' ')
		.map((part) => part[0])
		.slice(0, 2)
		.join('');
}

export function rootGapLabel(person, courseId) {
	const course = person.courses[courseId];
	if (!course) return '—';
	if (!Object.values(course.scores).some((v) => v != null)) return '—';
	if (!course.rootGaps.length) return 'None';
	return course.rootGaps.map((id) => conceptById(courseId, id)?.short ?? id).join(', ');
}
