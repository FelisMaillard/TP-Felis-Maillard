#include "User.h"
#include <algorithm>

User::User(int id, const std::string& login, const std::string& password,
           const std::string& firstName, const std::string& lastName,
           const std::string& email,    const std::string& role)
    : id(id), login(login), password(password),
      firstName(firstName), lastName(lastName),
      email(email), role(role) {}

int         User::getId()        const { return id; }
std::string User::getLogin()     const { return login; }
std::string User::getPassword()  const { return password; }
std::string User::getFirstName() const { return firstName; }
std::string User::getLastName()  const { return lastName; }
std::string User::getEmail()     const { return email; }
std::string User::getRole()      const { return role; }

const std::vector<Workstation*>& User::getWorkstations() const {
    return workstations;
}

void User::setPassword(const std::string& p) { password = p; }
void User::setEmail(const std::string& e)    { email    = e; }
void User::setRole(const std::string& r)     { role     = r; }

void User::addWorkstation(Workstation* ws) {
    auto it = std::find(workstations.begin(), workstations.end(), ws);
    if (it == workstations.end()) {
        workstations.push_back(ws);
    }
}

void User::removeWorkstation(Workstation* ws) {
    workstations.erase(
        std::remove(workstations.begin(), workstations.end(), ws),
        workstations.end()
    );
}

std::ostream& operator<<(std::ostream& os, const User& u) {
    os << "User(id=" << u.id
       << ", login='"   << u.login
       << "', name='"   << u.firstName << " " << u.lastName
       << "', email='"  << u.email
       << "', role='"   << u.role
       << "', workstations=" << u.workstations.size() << ")";
    return os;
}
