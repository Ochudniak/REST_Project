import { useEffect, useState } from "react";
import { UserContext } from "./UserContext";

export function UserProvider({ children }) {
  const [currentUser, setCurrentUserState] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("auctionUser"));
    } catch {
      return null;
    }
  });

  useEffect(() => {
    if (!currentUser) localStorage.removeItem("auctionUser");
  }, [currentUser]);

  const setCurrentUser = (user) => {
    if (user) {
      localStorage.setItem("auctionUser", JSON.stringify(user));
    } else {
      localStorage.removeItem("auctionUser");
    }
    setCurrentUserState(user);
  };

  return (
    <UserContext.Provider value={{ currentUser, setCurrentUser }}>
      {children}
    </UserContext.Provider>
  );
}
