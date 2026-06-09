import streamlit as st

def process_broadcast(sender, payload, current_knowledge, n, dry_run=False):
    """
    Simulates the true broadcast channel. EVERY device listens to the payload.
    Returns a list of strings detailing who learned what from the broadcast.
    """
    updated = []
    
    if "⊕" in payload:
        parts = payload.split(" ⊕ ")
        msgA = int(parts[0].replace('x', ''))
        msgB = int(parts[1].replace('x', ''))

        for device in range(1, n + 1):
            if device == sender: continue
            
            if msgA in current_knowledge[device] and msgB not in current_knowledge[device]:
                if not dry_run: current_knowledge[device].add(msgB)
                updated.append(f"Device {device} decoded x{msgB}")
                
            elif msgB in current_knowledge[device] and msgA not in current_knowledge[device]:
                if not dry_run: current_knowledge[device].add(msgA)
                updated.append(f"Device {device} decoded x{msgA}")
                
    else:
        msg = int(payload.replace('x', ''))
        for device in range(1, n + 1):
            if device == sender: continue
            
            if msg not in current_knowledge[device]:
                if not dry_run: current_knowledge[device].add(msg)
                updated.append(f"Device {device} saved x{msg}")
                
    return updated

def run_generalized_protocol(n, caches):
    current_knowledge = {i: set(caches[i]) for i in range(1, n + 1)}
    all_msgs = set(range(1, n + 1))
    schedule = []
    
    # ---------------------------------------------------------
    # PART 1: INITIAL MESSAGES
    # ---------------------------------------------------------
    st.header("Part 1: Initial Messages Available in Each Device")
    for device, files in caches.items():
        sorted_files = ", ".join([f"x{f}" for f in sorted(list(files))])
        st.write(f"**Device {device}** contains side-information: `{{{sorted_files}}}`")
    
    # PHASE 1: Find the Super-Node Candidate
    candidate = max(current_knowledge, key=lambda k: len(current_knowledge[k]))
    
    while len(current_knowledge[candidate]) < n:
        missing_for_candidate = list(all_msgs - current_knowledge[candidate])[0]
        helper = next((i for i in range(1, n + 1) if missing_for_candidate in current_knowledge[i]), None)
        
        if not helper:
            st.error("DEADLOCK: Messages missing from the network configuration.")
            return

        best_payload = f"x{missing_for_candidate}"
        max_impact = process_broadcast(helper, best_payload, current_knowledge, n, dry_run=True)
        
        for known_msg in current_knowledge[candidate]:
            if known_msg in current_knowledge[helper] and known_msg != missing_for_candidate:
                test_payload = f"x{known_msg} ⊕ x{missing_for_candidate}"
                test_impact = process_broadcast(helper, test_payload, current_knowledge, n, dry_run=True)
                if len(test_impact) > len(max_impact):
                    best_payload = test_payload
                    max_impact = test_impact
        
        updates = process_broadcast(helper, best_payload, current_knowledge, n, dry_run=False)
        schedule.append({'phase': 'ELECTION', 'sender': helper, 'payload': best_payload, 'impact': updates})

    # PHASE 2: Server Distribution
    while True:
        missing_anywhere = set()
        for device in range(1, n + 1):
            missing_anywhere.update(all_msgs - current_knowledge[device])
            
        if not missing_anywhere:
            break
            
        missing_list = list(missing_anywhere)
        best_payload = f"x{missing_list[0]}"
        max_impact = process_broadcast(candidate, best_payload, current_knowledge, n, dry_run=True)
        
        for i in range(len(missing_list)):
            for j in range(i + 1, len(missing_list)):
                test_payload = f"x{missing_list[i]} ⊕ x{missing_list[j]}"
                test_impact = process_broadcast(candidate, test_payload, current_knowledge, n, dry_run=True)
                if len(test_impact) > len(max_impact):
                    best_payload = test_payload
                    max_impact = test_impact
        
        updates = process_broadcast(candidate, best_payload, current_knowledge, n, dry_run=False)
        schedule.append({'phase': 'DISTRIBUTION', 'sender': candidate, 'payload': best_payload, 'impact': updates})
            
    # ---------------------------------------------------------
    # PART 2: FULL TRANSMISSION DETAILS
    # ---------------------------------------------------------
    st.divider()
    st.header("Part 2: Full Transmission Details")
    
    current_phase = ""
    
    for index, event in enumerate(schedule, 1):
        if event['phase'] == 'ELECTION' and current_phase != 'ELECTION':
            st.subheader("Phase 1: Server Election")
            st.info(f"**Goal:** Device {candidate} has the most initial messages. The network focuses on upgrading it to a Server.")
            current_phase = 'ELECTION'
            
        elif event['phase'] == 'DISTRIBUTION' and current_phase != 'DISTRIBUTION':
            st.subheader("Phase 2: Server Distribution")
            st.info(f"**Goal:** Device {candidate} now possesses all messages and acts as the Server to satisfy the rest of the network.")
            current_phase = 'DISTRIBUTION'

        # Use expanders to make the rounds look like clean cards
        with st.expander(f"Transmission Round {index} (Sender: Device {event['sender']})", expanded=True):
            st.markdown(f"**Broadcast Payload:** `{event['payload']}`")
            if event['impact']:
                st.markdown(f"**Network Updates:** {', '.join(event['impact'])}")
            else:
                st.markdown("**Network Updates:** No changes")

    # ---------------------------------------------------------
    # PART 3: FINAL STATE
    # ---------------------------------------------------------
    st.divider()
    st.header("Part 3: Final State (Messages Possessed)")
    for device in sorted(current_knowledge.keys()):
        sorted_files = ", ".join([f"x{f}" for f in sorted(list(current_knowledge[device]))])
        st.write(f"**Device {device}** now possesses: `{{{sorted_files}}}`")
        
    st.success("Success: All network demands have been satisfied completely.")

# =========================================================
# STREAMLIT UI LAYOUT
# =========================================================
st.set_page_config(page_title="EIC Simulator", layout="wide")
st.title("Generalized Hybrid EIC Simulator")

# Configure the Sidebar
st.sidebar.header("Network Configuration")
n = st.sidebar.number_input("Number of Devices/Messages (N):", min_value=1, max_value=20, value=4, step=1)

st.sidebar.subheader("Side Information Sets")
st.sidebar.caption("Enter comma-separated numbers (e.g., 2, 3)")

caches = {}
for i in range(1, n + 1):
    raw = st.sidebar.text_input(f"Device {i}:", key=f"dev_{i}")
    if raw.strip():
        try:
            cleaned = raw.replace('x', '').replace('X', '').replace(' ', '')
            caches[i] = set(int(val) for val in cleaned.split(','))
        except ValueError:
            st.sidebar.error(f"Invalid format in Device {i}. Use numbers separated by commas.")
            caches[i] = set()
    else:
        caches[i] = set()

# Main Execution Area
if st.sidebar.button("Run Simulation", type="primary"):
    run_generalized_protocol(n, caches)
else:
    st.info("👈 Configure the network in the sidebar and click **Run Simulation** to view the results.")