#include "fsplGate.h"

#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>

static int fail(const char* msg)
{
  std::cerr << msg << "\n";
  return 1;
}

// The production gate is this function. u0 >= 10*rs skips FSPL even when
// the point-source chi-square is above the threshold.
static int check_predicate()
{
  const double rs = 1.0e-3;
  const double min_chi = 50.0;
  const double high = 100.0;

  if(!fspl_fit_warranted(0.0, rs, high, min_chi))
    return fail("u0 = 0 should run FSPL");
  if(!fspl_fit_warranted(9.999 * rs, rs, high, min_chi))
    return fail("|u0| just below 10 rs should run FSPL");
  if(!fspl_fit_warranted(-9.999 * rs, rs, high, min_chi))
    return fail("negative u0 just below 10 rs should run FSPL");
  if(fspl_fit_warranted(10.0 * rs, rs, high, min_chi))
    return fail("u0 == 10 rs should skip FSPL");
  if(fspl_fit_warranted(-10.0 * rs, rs, high, min_chi))
    return fail("u0 == -10 rs should skip FSPL");
  if(fspl_fit_warranted(1.0, rs, high, min_chi))
    return fail("|u0| > 10 rs should skip FSPL");
  if(fspl_fit_warranted(0.0, rs, min_chi, min_chi))
    return fail("chi-square equal to the threshold should skip FSPL");
  if(!fspl_fit_warranted(0.0, rs, std::nextafter(min_chi, 1.0e300), min_chi))
    return fail("chi-square just above the threshold should run FSPL");
  return 0;
}

// argv[1] is src/detectionCuts.cpp. Confirms fit_current_series calls the
// gate with Event->u0 and Event->rs, and that the ungated chi-square-only
// condition is gone.
static int check_call_site(const std::string& path)
{
  std::ifstream in(path.c_str());
  if(!in)
    return fail("could not read detectionCuts.cpp");
  std::stringstream buffer;
  buffer << in.rdbuf();
  const std::string src = buffer.str();
  const std::string call =
    "fspl_fit_warranted(Event->u0, Event->rs,";
  if(src.find(call) == std::string::npos)
    return fail("fit_current_series does not gate on Event->u0 and Event->rs");
  if(src.find("No |umin| < 10 rs gate") != std::string::npos)
    return fail("the ungated finite-source comment is still present");
  if(src.find("abs(Event->umin)") != std::string::npos)
    return fail("the gate still consults Event->umin");
  return 0;
}

int main(int argc, char** argv)
{
  if(int status = check_predicate())
    return status;
  if(argc >= 2)
    {
      if(int status = check_call_site(argv[1]))
	return status;
    }
  std::cout << "FSPL is skipped when |u0| >= 10 rs\n";
  return 0;
}
