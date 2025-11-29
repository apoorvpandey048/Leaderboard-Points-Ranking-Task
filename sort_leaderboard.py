import csv
from collections import Counter
from typing import List, Tuple

def parse_value(val):
    """Convert value to float, treating D$Q and - as 0"""
    if val in ['D$Q', '-', '']:
        return 0.0
    # Remove commas from numbers like "1,001"
    val = val.replace(',', '')
    try:
        return float(val)
    except ValueError:
        return 0.0

def read_leaderboard(filename):
    """Read and parse the leaderboard CSV"""
    players = []
    
    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        rows = list(reader)
    
    # Find the leaderboard section (starts at row 1, header at row 0)
    # Player data starts at row 2 (index 2)
    leaderboard_start = 2
    leaderboard_end = 27  # Row 27 is "Points Totals"
    
    # Find spending section (starts after empty rows)
    spending_start = 32  # Row 32 has first player spending data
    
    for i in range(leaderboard_start, leaderboard_end):
        row = rows[i]
        if len(row) < 25:
            continue
            
        player_name = row[1]
        if not player_name or player_name == 'Points Totals':
            continue
        
        # Parse points for rounds R01-R22 (columns 2-23)
        round_scores = []
        for j in range(2, 24):  # R01 to R22
            score = parse_value(row[j])
            round_scores.append(score)
        
        # Parse total points (column 26)
        total_points = parse_value(row[26]) if len(row) > 26 else 0
        
        # Parse total spending (column 27)
        total_spending = parse_value(row[27]) if len(row) > 27 else 0
        
        players.append({
            'name': player_name,
            'round_scores': round_scores,
            'total_points': total_points,
            'total_spending': total_spending,
            'original_row': row
        })
    
    # Read spending data for each player
    spending_data = {}
    for i in range(spending_start, spending_start + 25):  # Player spending rows
        if i >= len(rows):
            break
        row = rows[i]
        if len(row) < 25:
            continue
        player_name = row[1]
        if not player_name or player_name == 'Spending Totals':
            continue
        
        round_spending = []
        for j in range(2, 24):  # R01 to R22 spending
            spend = parse_value(row[j])
            round_spending.append(spend)
        
        spending_data[player_name] = {
            'round_spending': round_spending,
            'spending_row': row
        }
    
    # Add spending data to players
    for player in players:
        if player['name'] in spending_data:
            player['spending_row'] = spending_data[player['name']]['spending_row']
        else:
            player['spending_row'] = None
    
    return players, rows

def get_score_counts(scores):
    """Get sorted list of (score, count) tuples in descending order by score"""
    # Filter out zeros
    non_zero_scores = [s for s in scores if s > 0]
    counter = Counter(non_zero_scores)
    # Sort by score descending
    return sorted(counter.items(), key=lambda x: x[0], reverse=True)

def compare_countback(player1, player2):
    """
    Compare two players using countback system.
    Returns: -1 if player1 should rank higher, 1 if player2 should rank higher, 0 if tied
    """
    scores1 = get_score_counts(player1['round_scores'])
    scores2 = get_score_counts(player2['round_scores'])
    
    # Compare highest scores and their occurrences
    i, j = 0, 0
    
    while i < len(scores1) or j < len(scores2):
        score1, count1 = scores1[i] if i < len(scores1) else (0, 0)
        score2, count2 = scores2[j] if j < len(scores2) else (0, 0)
        
        if score1 > score2:
            return -1  # player1 ranks higher (has higher score)
        elif score2 > score1:
            return 1   # player2 ranks higher
        else:  # score1 == score2
            # Compare occurrences - more occurrences ranks higher
            if count1 > count2:
                return -1
            elif count2 > count1:
                return 1
            else:
                # Same score, same occurrences, move to next score level
                i += 1
                j += 1
    
    return 0  # Complete tie

def sort_players(players):
    """Sort players according to the specified criteria"""
    
    # Group players by total points
    points_groups = {}
    for player in players:
        pts = player['total_points']
        if pts not in points_groups:
            points_groups[pts] = []
        points_groups[pts].append(player)
    
    sorted_players = []
    tied_groups = []  # Track groups that need alphabetical sorting and red highlighting
    
    # Sort by total points (descending)
    for points in sorted(points_groups.keys(), reverse=True):
        group = points_groups[points]
        
        if len(group) == 1:
            sorted_players.append(group[0])
        else:
            # Apply tiebreakers
            # First tiebreaker: spending (ascending - lower is better)
            spending_groups = {}
            for player in group:
                spend = player['total_spending']
                if spend not in spending_groups:
                    spending_groups[spend] = []
                spending_groups[spend].append(player)
            
            for spending in sorted(spending_groups.keys()):
                subgroup = spending_groups[spending]
                
                if len(subgroup) == 1:
                    sorted_players.append(subgroup[0])
                else:
                    # Apply countback system
                    # Sort using custom comparison
                    from functools import cmp_to_key
                    subgroup_sorted = sorted(subgroup, key=cmp_to_key(compare_countback))
                    
                    # Check if countback resolved all ties
                    final_tied = []
                    current_group = [subgroup_sorted[0]]
                    
                    for i in range(1, len(subgroup_sorted)):
                        if compare_countback(subgroup_sorted[i-1], subgroup_sorted[i]) == 0:
                            current_group.append(subgroup_sorted[i])
                        else:
                            if len(current_group) > 1:
                                # Alphabetically sort this tied group
                                current_group.sort(key=lambda x: x['name'])
                                final_tied.extend(current_group)
                            sorted_players.extend(current_group)
                            current_group = [subgroup_sorted[i]]
                    
                    # Handle last group
                    if len(current_group) > 1:
                        current_group.sort(key=lambda x: x['name'])
                        final_tied.extend(current_group)
                    sorted_players.extend(current_group)
                    
                    if final_tied:
                        tied_groups.append(final_tied)
    
    return sorted_players, tied_groups

def write_sorted_leaderboard(original_rows, sorted_players, tied_groups, output_filename):
    """Write the sorted leaderboard to a new CSV file"""
    
    # Create set of tied player names for marking
    tied_names = set()
    for group in tied_groups:
        for player in group:
            tied_names.add(player['name'])
    
    with open(output_filename, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        
        # Write header
        writer.writerow(original_rows[0])
        writer.writerow(original_rows[1])
        
        # Write sorted leaderboard
        for rank, player in enumerate(sorted_players, start=1):
            row = player['original_row'].copy()
            row[0] = str(rank)  # Update position
            
            # Mark tied players (we'll note this in a comment, CSV doesn't support color)
            if player['name'] in tied_names:
                row[1] = f"**{player['name']}**"  # Mark with asterisks
            
            writer.writerow(row)
        
        # Write totals row
        writer.writerow(original_rows[27])
        
        # Write empty rows
        writer.writerow(original_rows[28])
        writer.writerow(original_rows[29])
        writer.writerow(original_rows[30])
        
        # Write spending section header
        writer.writerow(original_rows[31])
        writer.writerow(original_rows[32])
        
        # Write spending data in same order as sorted players
        for rank, player in enumerate(sorted_players, start=1):
            if player['spending_row']:
                row = player['spending_row'].copy()
                row[0] = str(rank)  # Update position
                
                if player['name'] in tied_names:
                    row[1] = f"**{player['name']}**"  # Mark with asterisks
                
                writer.writerow(row)
        
        # Write remaining rows if any
        if len(original_rows) > 57:
            for i in range(57, len(original_rows)):
                writer.writerow(original_rows[i])

def generate_report(sorted_players, tied_groups):
    """Generate a detailed report of the sorting"""
    report = []
    report.append("=" * 80)
    report.append("LEADERBOARD SORTING REPORT")
    report.append("=" * 80)
    report.append("")
    
    report.append(f"Total players: {len(sorted_players)}")
    report.append("")
    
    report.append("SORTED RANKING:")
    report.append("-" * 80)
    for rank, player in enumerate(sorted_players, start=1):
        report.append(f"{rank:2d}. {player['name']:35s} - {player['total_points']:6.0f} pts - ${player['total_spending']:.2f}m")
    
    report.append("")
    report.append("=" * 80)
    
    if tied_groups:
        report.append("UNRESOLVED TIES (marked with **):")
        report.append("-" * 80)
        for group in tied_groups:
            names = [p['name'] for p in group]
            points = group[0]['total_points']
            spending = group[0]['total_spending']
            report.append(f"Points: {points:.0f}, Spending: ${spending:.2f}m")
            for player in group:
                report.append(f"  - {player['name']}")
                # Show their score distribution
                score_counts = get_score_counts(player['round_scores'])
                score_str = ", ".join([f"{score:.0f}×{count}" for score, count in score_counts[:5]])
                report.append(f"    Top scores: {score_str}")
            report.append("")
    else:
        report.append("No unresolved ties - all rankings determined by criteria!")
        report.append("")
    
    report.append("=" * 80)
    report.append("TIEBREAKER CRITERIA APPLIED:")
    report.append("-" * 80)
    report.append("1. Total points (descending) - PRIMARY SORT")
    report.append("2. Total spending (ascending) - lower spending ranks higher")
    report.append("3. Countback system - highest score, then occurrence count")
    report.append("4. Alphabetical by name - for unresolved ties (marked with **)")
    report.append("")
    
    report.append("=" * 80)
    report.append("SUGGESTED ADDITIONAL TIEBREAKER:")
    report.append("-" * 80)
    report.append("")
    report.append("If all the above criteria fail to resolve a tie, the following additional")
    report.append("tiebreakers could be considered (in order of preference):")
    report.append("")
    report.append("1. MOST RECENT PERFORMANCE (Reverse Chronological Countback):")
    report.append("   Compare the most recent event scores first (R22, R21, R20, etc.)")
    report.append("   Rationale: Rewards current form and momentum. In real racing series,")
    report.append("   recent performance often matters more than early season results.")
    report.append("")
    report.append("2. CONSISTENCY METRIC (Standard Deviation or Coefficient of Variation):")
    report.append("   Rank by lowest standard deviation of scores (most consistent performer)")
    report.append("   Rationale: Rewards reliability and consistency over the season, not just")
    report.append("   occasional high scores. A player who consistently scores well demonstrates")
    report.append("   sustainable performance.")
    report.append("")
    report.append("3. NUMBER OF PARTICIPATIONS:")
    report.append("   Rank by number of events participated in (most participations ranks higher)")
    report.append("   Rationale: Rewards commitment and participation. Players who show up for")
    report.append("   more events demonstrate greater dedication to the championship.")
    report.append("")
    report.append("4. BEST SINGLE EVENT PERFORMANCE:")
    report.append("   If countback already compared all scores, compare the absolute highest")
    report.append("   single score achieved by each player across all events.")
    report.append("   Rationale: Peak performance capability as a tiebreaker shows which player")
    report.append("   demonstrated the highest potential, even if briefly.")
    report.append("")
    report.append("5. SPENDING EFFICIENCY IN TOP PERFORMANCES:")
    report.append("   Compare average spending in rounds where player scored above their median.")
    report.append("   Rationale: Identifies which player achieved their best results more")
    report.append("   cost-effectively, showing better resource management skills.")
    report.append("")
    report.append("RECOMMENDATION:")
    report.append("The 'Most Recent Performance' tiebreaker is recommended as it's objective,")
    report.append("easy to understand, and commonly used in motorsport (e.g., Formula 1 uses")
    report.append("countback from most recent race). It also naturally resolves ties without")
    report.append("requiring complex calculations.")
    report.append("=" * 80)
    
    return "\n".join(report)

def main():
    input_file = 'leaderboard.csv'
    output_file = 'leaderboard_sorted.csv'
    report_file = 'sorting_report.txt'
    
    print("Reading leaderboard...")
    players, original_rows = read_leaderboard(input_file)
    
    print(f"Found {len(players)} players")
    print("\nSorting players according to criteria...")
    
    sorted_players, tied_groups = sort_players(players)
    
    print("Writing sorted leaderboard...")
    write_sorted_leaderboard(original_rows, sorted_players, tied_groups, output_file)
    
    print("Generating report...")
    report = generate_report(sorted_players, tied_groups)
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n✓ Sorted leaderboard written to: {output_file}")
    print(f"✓ Detailed report written to: {report_file}")
    print("\nNote: Players with unresolved ties are marked with ** in the CSV")
    print("      (CSV format doesn't support color highlighting)")
    print("\n" + "=" * 80)
    print(report)

if __name__ == "__main__":
    main()
