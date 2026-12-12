// Badge shown next to a player who is not fully available, or null when he is fine.
// `t` is the translate function from useI18n(); labels live in the i18n catalog (status.*).
export function statusBadge(player, t) {
  if (player.status && player.status !== "a") {
    const known = ["i", "s", "u", "n", "d"].includes(player.status);
    return {
      label: t(known ? `status.${player.status}` : "status.u"),
      tone: player.status === "d" ? "doubtful" : "out",
    };
  }
  const chance = player.chance_of_playing_next_round;
  if (chance !== null && chance !== undefined && chance < 100) {
    return { label: t("status.d"), tone: "doubtful" };
  }
  return null;
}
