import streamlit as st
import pandas as pd
from collections import defaultdict

st.set_page_config(page_title="Court Scheduler", layout="wide")
st.title("Weekly Court Scheduler for Lawyers")

DAYS_OF_WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
SESSIONS = ["Morning", "Afternoon"]
MAX_CASES_LIMIT = 20

# Initialize session state
if 'lawyers' not in st.session_state:
    st.session_state.lawyers = []
if 'cases' not in st.session_state:
    st.session_state.cases = []
if 'waiting_list' not in st.session_state:
    st.session_state.waiting_list = []
if 'judges' not in st.session_state:
    st.session_state.judges = []

# Sidebar Navigation
menu = st.sidebar.radio("Go to:", ["Add Lawyers", "Add Cases", "Add Judges", "Generate Schedule", "Waiting List"])

# Add Judges
if menu == "Add Judges":
    st.header("Add Judge")

    with st.form("judge_form"):
        judge_name = st.text_input("Judge Name")
        max_cases = st.slider("Max Cases Per Session", 1, MAX_CASES_LIMIT, 14)
        submit_judge = st.form_submit_button("Add Judge")

        if submit_judge and judge_name:
            st.session_state.judges.append({
                'name': judge_name,
                'max_cases_per_session': max_cases
            })
            st.success(f"Added Judge {judge_name}.")

    if st.session_state.judges:
        st.subheader("Current Judges")
        st.table(pd.DataFrame(st.session_state.judges))

    st.markdown("---")
    st.subheader("Edit Judge")
    judge_names = [j['name'] for j in st.session_state.judges]
    selected_judge = st.selectbox("Select a Judge to Edit", judge_names, key="edit_judge_select")
    judge_data = next((j for j in st.session_state.judges if j['name'] == selected_judge), None)

    if judge_data:
        with st.form("edit_judge_form"):
            new_max_cases = st.slider("New Max Cases Per Session", 1, MAX_CASES_LIMIT, judge_data['max_cases_per_session'])
            submitted_edit = st.form_submit_button("Save Changes")

            if submitted_edit:
                for judge in st.session_state.judges:
                    if judge['name'] == selected_judge:
                        judge['max_cases_per_session'] = new_max_cases
                st.success(f"Updated Judge {selected_judge}.")
                st.warning("Please regenerate the schedule to reflect updated judge limits.")

    st.markdown("---")
    st.subheader("Remove Judge")
    selected_remove_judge = st.selectbox("Select a Judge to Remove", judge_names, key="remove_judge_select")
    if st.button("Remove Selected Judge"):
        st.session_state.judges = [j for j in st.session_state.judges if j['name'] != selected_remove_judge]
        for case in st.session_state.cases:
            if case.get('assigned_judge') == selected_remove_judge:
                case.pop('assigned_judge', None)
        st.success(f"Removed Judge {selected_remove_judge} and unassigned their cases.")

    st.markdown("---")
    st.subheader("Switch Judge on a Case")
    assigned_cases = [c for c in st.session_state.cases if 'assigned_judge' in c]
    if not assigned_cases:
        st.info("No cases with assigned judges to switch.")
    else:
        case_display = [f"{c['case_number']} (Def: {c['defendant']}, Judge: {c['assigned_judge']})" for c in assigned_cases]
        selected_case_display = st.selectbox("Select a Case", case_display)
        selected_case_index = case_display.index(selected_case_display)
        selected_case = assigned_cases[selected_case_index]

        new_judge = st.selectbox("Assign New Judge", [j for j in judge_names if j != selected_case['assigned_judge']])
        if st.button("Switch Judge"):
            for c in st.session_state.cases:
                if c['case_number'] == selected_case['case_number']:
                    c['assigned_judge'] = new_judge
            st.success(f"Judge switched to {new_judge} for case {selected_case['case_number']}.")
            st.warning("Please regenerate the schedule to apply the change.")

# Lawyer Input Page
if menu == "Add Lawyers":
    st.header("Add Lawyer")

    with st.form("lawyer_form"):
        name = st.text_input("Name")
        unavailable_days = st.multiselect("Unavailable Days (e.g., protection/prelim days)", DAYS_OF_WEEK)
        max_days = st.slider("Max Court Days Per Week", 1, 5, 2)
        max_per_session = st.slider("Max Cases Per Session", 1, 20, 4)

        submitted = st.form_submit_button("Add Lawyer")

        if submitted and name:
            st.session_state.lawyers.append({
                'name': name,
                'unavailable_days': unavailable_days,
                'max_days': max_days,
                'max_per_session': max_per_session
            })
            st.success(f"Added {name} to the lawyer roster.")

    if st.session_state.lawyers:
        st.subheader("Current Lawyers")
        lawyers_df = pd.DataFrame(st.session_state.lawyers)
        st.table(lawyers_df)

    st.markdown("---")
    st.subheader("Remove a Lawyer")

    lawyer_names = [lawyer['name'] for lawyer in st.session_state.lawyers]
    selected_lawyer = st.selectbox("Select a Lawyer to Remove", lawyer_names)

    if st.button("Remove Selected Lawyer"):
        st.session_state.lawyers = [lawyer for lawyer in st.session_state.lawyers if lawyer['name'] != selected_lawyer]
        st.session_state.cases = [case for case in st.session_state.cases if case['assigned_lawyer'] != selected_lawyer]
        st.success(f"Removed {selected_lawyer} and associated cases.")

    st.markdown("---")
    st.subheader("Edit a Lawyer")

    edit_lawyer_name = st.selectbox("Select a Lawyer to Edit", lawyer_names, key="edit_lawyer_select")
    selected_lawyer_data = next((lawyer for lawyer in st.session_state.lawyers if lawyer['name'] == edit_lawyer_name), None)

    if selected_lawyer_data:
        with st.form("edit_lawyer_form"):
            new_unavailable_days = st.multiselect("Unavailable Days", DAYS_OF_WEEK, default=selected_lawyer_data['unavailable_days'])
            new_max_days = st.slider("Max Court Days Per Week", 1, 5, selected_lawyer_data['max_days'])
            new_max_per_session = st.slider("Max Cases Per Session", 1, MAX_CASES_LIMIT, selected_lawyer_data.get('max_per_session', 4))

            submitted_edit = st.form_submit_button("Save Changes")

            if submitted_edit:
                for lawyer in st.session_state.lawyers:
                    if lawyer['name'] == edit_lawyer_name:
                        lawyer['unavailable_days'] = new_unavailable_days
                        lawyer['max_days'] = new_max_days
                        lawyer['max_per_session'] = new_max_per_session
                st.success(f"Updated {edit_lawyer_name}'s schedule preferences.")
                

# Case Input Page
elif menu == "Add Cases":
    st.subheader("Upload CSV to Load Cases Automatically")
    uploaded_file = st.file_uploader("Upload a CSV with columns: Lawyer, Defendant, Type", type="csv")

    if uploaded_file:
        df = pd.read_csv(uploaded_file)
        if 'Lawyer' in df.columns and 'Defendant' in df.columns and 'Type' in df.columns:
            count_added = 0
            for _, row in df.iterrows():
                lawyer_name = row['Lawyer']
                defendant = row['Defendant']
                case_type = row['Type']
                if lawyer_name not in [lawyer['name'] for lawyer in st.session_state.lawyers]:
                    st.session_state.lawyers.append({
                        'name': lawyer_name,
                        'unavailable_days': [],
                        'max_days': 2,
                        'max_per_session': 4
                    })
                case_number = f"CASE_{hash((lawyer_name, defendant, count_added)) % 100000}"
                st.session_state.cases.append({
                    'defendant': defendant,
                    'case_number': case_number,
                    'assigned_lawyer': lawyer_name,
                    'type': case_type
                })
                count_added += 1
            st.success(f"Uploaded and added {count_added} case(s) from the file.")
        else:
            st.error("CSV must contain 'Lawyer', 'Defendant', and 'Type' columns.")

    st.header("Add Case")
    lawyer_names = [lawyer['name'] for lawyer in st.session_state.lawyers]

    if not lawyer_names:
        st.warning("Please add at least one lawyer first.")
    else:
        with st.form("case_form"):
            defendant = st.text_input("Defendant Name")
            case_number = st.text_input("Case Number")
            assigned_lawyer = st.selectbox("Assigned Lawyer", lawyer_names)
            case_type = st.selectbox("Case Type", ["Plea", "Bond/Motion"])
            submitted = st.form_submit_button("Add Case")

            if submitted and defendant and case_number:
                st.session_state.cases.append({
                    'defendant': defendant,
                    'case_number': case_number,
                    'assigned_lawyer': assigned_lawyer,
                    'type': case_type
                })
                st.success(f"Added case for {defendant}.")

        if st.session_state.cases:
            st.subheader("Current Case List")
            st.table(pd.DataFrame(st.session_state.cases))

# Generate Schedule
elif menu == "Generate Schedule":
    st.header("Weekly Docket Schedule")

    if not st.session_state.lawyers or not st.session_state.cases or not st.session_state.judges:
        st.warning("Please ensure lawyers, cases, and judges have been added.")
    else:
        total_capacity = {
            day: {session: {judge['name']: judge['max_cases_per_session'] for judge in st.session_state.judges} for session in SESSIONS}
            for day in DAYS_OF_WEEK
        }

        schedule = {day: {session: [] for session in SESSIONS} for day in DAYS_OF_WEEK}
        session_counts = {
            day: {session: {
                'lawyer': defaultdict(int),
                'judge': defaultdict(int),
                'assigned_cases': []
            } for session in SESSIONS} for day in DAYS_OF_WEEK
        }

        lawyer_info = {
            lawyer['name']: {
                'count': 0,
                'unavailable': set(lawyer['unavailable_days']),
                'max': lawyer['max_days'],
                'max_per_session': lawyer.get('max_per_session', 4),
                'days_assigned': set()
            } for lawyer in st.session_state.lawyers
        }

        def get_unique_defendants(cases):
            return set(case['defendant'] for case in cases)

        def assign_case(case):
            for day in DAYS_OF_WEEK:
                if day in lawyer_info[case['assigned_lawyer']]['unavailable']:
                    continue
                for session in SESSIONS:
                    if session_counts[day][session]['lawyer'][case['assigned_lawyer']] >= lawyer_info[case['assigned_lawyer']]['max_per_session']:
                        continue

                    if len(lawyer_info[case['assigned_lawyer']]['days_assigned']) >= lawyer_info[case['assigned_lawyer']]['max'] and \
                       day not in lawyer_info[case['assigned_lawyer']]['days_assigned']:
                        continue

                    preferred_judge = case.get('assigned_judge')
                    judges_to_try = [preferred_judge] if preferred_judge else [j['name'] for j in st.session_state.judges]

                    for judge_name in judges_to_try:
                        if session_counts[day][session]['judge'][judge_name] < total_capacity[day][session][judge_name]:
                            case['assigned_judge'] = judge_name
                            schedule[day][session].append(case)
                            session_counts[day][session]['lawyer'][case['assigned_lawyer']] += 1
                            session_counts[day][session]['judge'][judge_name] += 1
                            session_counts[day][session]['assigned_cases'].append(case)
                            lawyer_info[case['assigned_lawyer']]['days_assigned'].add(day)
                            lawyer_info[case['assigned_lawyer']]['count'] += 1
                            return True
            return False

        st.session_state.waiting_list = []

        for case in st.session_state.cases:
            if not assign_case(case):
                st.session_state.waiting_list.append(case)

        for day in DAYS_OF_WEEK:
            st.subheader(day)
            for session in SESSIONS:
                st.markdown(f"**{session}**")
                if not schedule[day][session]:
                    st.write("No cases assigned.")
                else:
                    grouped = defaultdict(list)
                    for case in schedule[day][session]:
                        key = (case['defendant'], case['assigned_lawyer'], case['assigned_judge'], case['type'])
                        grouped[key].append(case['case_number'])

                    for (defendant, lawyer_name, judge_name, case_type), case_numbers in grouped.items():
                        with st.expander(f"{defendant} - Lawyer: {lawyer_name} - Judge: {judge_name} ({len(case_numbers)} case(s), {case_type})"):
                            st.write("Case Numbers:")
                            for case_number in case_numbers:
                                st.write(f"- {case_number}")

# Waiting List Page
elif menu == "Waiting List":
    st.header("Unscheduled Cases Waiting List")
    if not st.session_state.waiting_list:
        st.info("No waiting cases. All cases have been scheduled.")
    else:
        grouped = defaultdict(list)
        for case in st.session_state.waiting_list:
            key = (case['defendant'], case['assigned_lawyer'], case['type'])
            grouped[key].append(case['case_number'])

        for (defendant, lawyer_name, case_type), case_numbers in grouped.items():
            with st.expander(f"{defendant} - Lawyer: {lawyer_name} ({len(case_numbers)} case(s), {case_type})"):
                st.write("Case Numbers:")
                for case_number in case_numbers:
                    st.write(f"- {case_number}")
